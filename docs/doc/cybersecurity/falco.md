---
title: "Falco: detección en tiempo de ejecución"
description: "Falco en hosts Debian/Ubuntu y en Kubernetes: qué ve y qué no, instalación, reglas propias, ajuste del ruido, envío de alertas con Falcosidekick y averías frecuentes."
keywords: "falco, runtime security, ebpf, modern_ebpf, syscalls, falcosidekick, helm, kubernetes, reglas falco"
tags: ['cybersecurity', 'monitoring', 'linux', 'kubernetes', 'ebpf']
updated: 2027-01-02
difficulty: intermediate
estimated_time: 19 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-27
prerequisites:
  - "Linux x86_64 o aarch64 con kernel 5.8 o posterior y BTF"
  - "systemd y journalctl"
  - "Para la parte de Kubernetes: kubectl y Helm"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Falco: detección en tiempo de ejecución

## El problema

El escáner de imágenes dijo que todo estaba bien, el firewall solo deja pasar lo previsto y las métricas están en verde. Nada de eso te avisa de que un proceso acaba de leer `/etc/shadow`, o de que alguien ha abierto una shell en un contenedor que nunca debería tener una.

[Falco](https://falco.org/docs/) cubre ese hueco: observa lo que los procesos le piden al kernel, lo compara con reglas y emite una alerta. **Detecta, no bloquea.**

!!! note "Qué cubre y qué no"
    Aquí está Falco en detalle: instalación, reglas, ruido, salida de alertas y diagnóstico. Cómo encaja con un SIEM está en [Monitoreo de Seguridad](monitoreo_seguridad.md), y qué hacer cuando salta algo, en [Respuesta a Incidentes](respuesta_incidentes.md).

## 📋 Tabla de Contenidos

- [Qué ve y qué no](#que-ve-y-que-no)
- [Instalación en Debian y Ubuntu](#instalacion-en-debian-y-ubuntu)
- [Instalación en Kubernetes](#instalacion-en-kubernetes)
- [Una regla propia](#una-regla-propia)
- [Ajustar el ruido](#ajustar-el-ruido)
- [Sacar las alertas](#sacar-las-alertas)
- [Comprobar que funciona](#comprobar-que-funciona)
- [Troubleshooting](#troubleshooting)
- [Cuándo no compensa](#cuando-no-compensa)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Qué ve y qué no

La fuente principal son las **llamadas al sistema** (syscalls): ejecutar un programa, abrir un fichero, conectar un socket. Para capturarlas Falco usa un *driver* en el kernel. El predeterminado es [`modern_ebpf`](https://falco.org/docs/concepts/event-sources/kernel/), que va incluido en el binario y no hay que compilar; necesita un kernel con *ring buffer* BPF y BTF, algo que se cumple normalmente a partir de 5.8. La alternativa es el módulo de kernel (`kmod`).

```mermaid
flowchart LR
    A[Proceso o contenedor] -->|syscall| B[Kernel]
    B -->|modern_ebpf| C[Falco]
    D[Reglas YAML] --> C
    C --> E[stdout / syslog]
    C -->|http_output| F[Falcosidekick]
    F --> G[Chat, Alertmanager, etc.]
```

Con un solo agente por máquina ves los procesos del host y los de todos sus contenedores, porque comparten kernel. Hay cosas que quedan fuera:

| No esperes que Falco... | Para eso |
|---|---|
| Impida la acción | SELinux, AppArmor, seccomp, políticas de admisión |
| Encuentre CVE en imágenes o paquetes | [Escaneo de vulnerabilidades](escaneo_vulnerabilidades.md) |
| Entienda una inyección SQL o el contenido de una petición TLS | Logs de aplicación, WAF |
| Vea la API de Kubernetes solo con syscalls | El plugin [`k8saudit`](https://falco.org/docs/concepts/plugins/), que lee los eventos de auditoría |
| Sobreviva a quien ya es root en el host | Enviar las alertas fuera de la máquina al momento |

## Instalación en Debian y Ubuntu

Con el [repositorio oficial](https://falco.org/docs/setup/packages/):

```bash
curl -fsSL https://falco.org/repo/falcosecurity-packages.asc | \
  sudo gpg --dearmor -o /usr/share/keyrings/falco-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/falco-archive-keyring.gpg] https://download.falco.org/packages/deb stable main" | \
  sudo tee /etc/apt/sources.list.d/falcosecurity.list
sudo apt-get update
sudo FALCO_FRONTEND=noninteractive FALCO_DRIVER_CHOICE=modern_ebpf apt-get install -y falco
systemctl status falco-modern-bpf.service
```

Las variables evitan el asistente y fijan el driver. Con `modern_ebpf` no necesitas `dkms` ni las cabeceras del kernel.

El paquete trae además `falcoctl-artifact-follow.service`, que actualiza las reglas de fábrica por su cuenta. Si prefieres cambiarlas solo cuando tú decidas, instala con `FALCOCTL_ENABLED=no`.

Falco escribe por defecto en la salida estándar y en syslog, así que en un host las alertas se leen con `journalctl`:

```bash
sudo journalctl -u falco-modern-bpf.service -f
```

## Instalación en Kubernetes

El [chart oficial](https://github.com/falcosecurity/charts/tree/master/charts/falco) despliega un DaemonSet, un pod por nodo. Guarda la configuración en un fichero para no depender de una cadena de `--set`:

```yaml
# falco-values.yaml
driver:
  kind: modern_ebpf
tty: true          # vuelca las alertas al log en cuanto se emiten
```

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm upgrade --install falco falcosecurity/falco \
  --namespace falco --create-namespace \
  --version 9.2.2 -f falco-values.yaml
kubectl -n falco rollout status daemonset/falco
```

La versión 9.2.2 del chart instala Falco 0.45.2. Mira las [publicaciones](https://github.com/falcosecurity/charts/releases) antes de copiar el número.

!!! warning "Pod Security Admission"
    El pod de Falco necesita privilegios sobre el nodo. Si tu clúster aplica los niveles `baseline` o `restricted` por defecto, etiqueta el namespace con `pod-security.kubernetes.io/enforce=privileged` o el DaemonSet no creará pods.

## Una regla propia

Una [regla](https://falco.org/docs/concepts/rules/) tiene condición, mensaje y prioridad. Se apoya en **macros** (trozos de condición con nombre) y **listas**. Las de fábrica están en [`falco_rules.yaml`](https://github.com/falcosecurity/rules/blob/main/rules/falco_rules.yaml); las tuyas van aparte.

Este ejemplo avisa cuando un proceso de un contenedor abre para escritura algo bajo `/etc`:

```yaml
# /etc/falco/rules.d/propias.yaml
- rule: Write below etc in container
  desc: A container process opened a file under /etc for writing
  condition: >
    open_write
    and container
    and fd.name startswith /etc/
  exceptions:
    - name: expected_writer
      fields: [container.image.repository, proc.name]
  output: >
    Write below /etc in a container | file=%fd.name process=%proc.name
    command=%proc.cmdline image=%container.image.repository
    k8s_ns=%k8s.ns.name k8s_pod=%k8s.pod.name
  priority: WARNING
  tags: [container, filesystem, local]
```

`open_write` y `container` son macros de las reglas de fábrica. Por eso, al validar, hay que cargar los dos ficheros y en este orden:

```bash
sudo falco -V /etc/falco/falco_rules.yaml -V /etc/falco/rules.d/propias.yaml
```

Con la configuración por defecto Falco vigila esos ficheros y recarga las reglas al guardar. En Kubernetes, la misma regla va en el valor `customRules`, que el chart monta en `/etc/falco/rules.d`:

```yaml
# se añade a falco-values.yaml
customRules:
  propias.yaml: |-
    - rule: Write below etc in container
      desc: A container process opened a file under /etc for writing
      condition: open_write and container and fd.name startswith /etc/
      exceptions:
        - name: expected_writer
          fields: [container.image.repository, proc.name]
      output: Write below /etc in a container | file=%fd.name process=%proc.name image=%container.image.repository
      priority: WARNING
      tags: [container, filesystem, local]
```

!!! warning "Gana la primera regla que coincide"
    El valor por defecto es [`rule_matching: first`](https://github.com/falcosecurity/falco/blob/master/falco.yaml): para un mismo evento solo dispara la primera regla que cumple, en orden de carga. Las de fábrica se cargan antes, así que pueden tapar la tuya. `rule_matching: all` evalúa todas, con más coste.

## Ajustar el ruido

No edites `falco_rules.yaml`: la actualización lo sustituye. Todo se cambia desde tus ficheros con [`override`](https://falco.org/docs/concepts/rules/overriding/). De más fino a más grueso:

**1. Añadir una excepción** a una regla, para una imagen y un proceso concretos:

```yaml
- rule: Write below etc in container
  exceptions:
    - name: expected_writer
      values:
        - [docker.io/library/nginx, sed]
  override:
    exceptions: append
```

**2. Redefinir una macro** pensada para eso. Muchas reglas de fábrica incluyen macros `user_*` vacías que puedes rellenar:

```yaml
- macro: user_expected_terminal_shell_in_container_conditions
  condition: (container.image.repository = docker.io/library/nginx)
  override:
    condition: replace
```

**3. Desactivar la regla**, solo si no te sirve en ningún caso:

```yaml
- rule: Terminal shell in container
  enabled: false
  override:
    enabled: replace
```

Estos bloques van en un fichero que se cargue después de la definición que modifican, o en el mismo fichero más abajo. Las [excepciones](https://falco.org/docs/concepts/rules/exceptions/) son preferibles a ir encadenando `and not ...` en la condición.

Además, `priority` en `falco.yaml` (por defecto `debug`) descarta las reglas por debajo del nivel que pongas, y cada salida de Falcosidekick admite su propia prioridad mínima.

## Sacar las alertas

Una alerta que se queda en el journal de un servidor no la lee nadie. [Falcosidekick](https://github.com/falcosecurity/falcosidekick) recibe los eventos por HTTP y los reparte a chat, Alertmanager, almacenes de logs y otros destinos. El ejemplo usa Telegram.

### En un host

Guarda los secretos en `/etc/falcosidekick.env`, legible solo por root (`chmod 600`):

```ini
TELEGRAM_TOKEN=<token-del-bot>
TELEGRAM_CHATID=<id-del-chat>
TELEGRAM_MINIMUMPRIORITY=warning
```

```bash
sudo docker run -d --name falcosidekick --restart unless-stopped \
  -p 127.0.0.1:2801:2801 --env-file /etc/falcosidekick.env \
  falcosecurity/falcosidekick:2.35.1
```

Y dile a Falco que envíe JSON a ese puerto:

```yaml
# /etc/falco/config.d/outputs.yaml
json_output: true
http_output:
  enabled: true
  url: http://127.0.0.1:2801/
```

```bash
sudo systemctl restart falco-modern-bpf.service
curl -X POST http://127.0.0.1:2801/test
```

El endpoint `/test` manda un evento de prueba a las salidas configuradas. Con prioridad mínima alta puede que se filtre: baja el umbral mientras pruebas.

### En Kubernetes

Falcosidekick es una dependencia del chart de Falco y, al activarlo, el propio chart configura `json_output` y `http_output`. Los secretos, en un Secret y no en `values.yaml`:

```bash
kubectl -n falco create secret generic falcosidekick-telegram \
  --from-env-file=falcosidekick.env
```

```yaml
# se añade a falco-values.yaml
falcosidekick:
  enabled: true
  config:
    existingSecret: falcosidekick-telegram
```

Vuelve a lanzar el `helm upgrade --install` de antes. Falco 0.45.2 va con el chart 0.14 de Falcosidekick (versión 2.35.1); la rama 3.x, en beta, cambia el formato de configuración, así que no mezcles ejemplos.

## Comprobar que funciona

Una herramienta de detección que nunca has visto saltar es una suposición. En el host:

```bash
sudo cat /etc/shadow > /dev/null
sudo journalctl -u falco-modern-bpf.service --since "2 minutes ago" | grep -i sensitive
```

Debe aparecer la regla de fábrica `Read sensitive file untrusted`. Para la regla propia, con Docker:

```bash
docker run --rm alpine sh -c 'echo test >> /etc/motd'
```

En Kubernetes:

```bash
kubectl run falco-test --image=nginx
kubectl wait --for=condition=Ready pod/falco-test
kubectl exec falco-test -- sh -c 'echo test >> /etc/motd'
kubectl logs -n falco -l app.kubernetes.io/name=falco -c falco --since=2m --tail=-1 | grep "below /etc"
kubectl delete pod falco-test
```

Para probar muchas reglas de golpe existe [`event-generator`](https://falco.org/docs/concepts/event-sources/kernel/sample-events/). Algunas acciones modifican ficheros, así que ejecútalo dentro de un contenedor y nunca en producción.

## Troubleshooting

| Síntoma | Causa probable | Arreglo |
|---|---|---|
| El servicio o el pod no arranca | Kernel sin BTF o demasiado antiguo, o permisos insuficientes | Mira el log, `uname -r` y que exista `/sys/kernel/btf/vmlinux`. Ver [errores de arranque](https://falco.org/docs/troubleshooting/start-up-error/) |
| Error al cargar reglas | Macro o campo desconocido, orden de ficheros o sangrado | `falco -V` con los ficheros en orden de carga |
| Tu regla no dispara | Otra regla anterior coincide con el mismo evento, o `priority` la descarta | Revisa `rule_matching` y el umbral de prioridad |
| Campos con `<NA>` | Metadatos del contenedor aún no disponibles o no aplicables | Ver [campos ausentes](https://falco.org/docs/troubleshooting/missing-fields/) |
| Aviso de eventos descartados | Falco no consume al ritmo que llegan las syscalls | Sube `engine.modern_ebpf.buf_size_preset` y simplifica reglas. Ver [eventos perdidos](https://falco.org/docs/troubleshooting/dropping/) |
| `kubectl logs` va con retraso | Salida con búfer | `tty: true` en el chart |
| No llega nada a Telegram | Falta `json_output`, URL mala o prioridad mínima alta | `POST /test` y logs de Falcosidekick |

## Cuándo no compensa

- **Nadie va a mirar las alertas.** Sin destinatario ni un primer paso acordado, solo acumulas registros.
- **No controlas el kernel.** En entornos sin nodos propios o sin DaemonSets privilegiados, como [AWS Fargate](https://docs.aws.amazon.com/eks/latest/userguide/fargate.html), no puedes desplegarlo así.
- **Lo básico sigue pendiente.** Parches, firewall, SSH sin contraseñas y [hardening](hardening_linux.md) reducen más riesgo que detectar tarde.
- **Buscas inventario, integridad de ficheros o correlación de logs.** Eso es terreno de un SIEM como [Wazuh](../monitoring/wazuh_logs.md).

Sí compensa con contenedores de imágenes ajenas, clústeres compartidos o servidores expuestos donde una shell inesperada es una señal clara.

## Buenas prácticas

- Guarda reglas propias y `falco-values.yaml` en Git, sin secretos, y valida con `falco -V` antes de desplegar.
- Empieza enviando solo `warning` o superior y amplía cuando el volumen sea asumible.
- Cada excepción, lo más estrecha posible y con un motivo escrito al lado.
- Vigila también a Falco: si el servicio se para, quieres saberlo.
- Repite la prueba de `/etc/shadow` después de cada actualización.

## Referencias

- [Documentación de Falco](https://falco.org/docs/)
- [Instalación en host](https://falco.org/docs/setup/packages/) y [en Kubernetes](https://falco.org/docs/setup/kubernetes/)
- [Driver y requisitos del kernel](https://falco.org/docs/concepts/event-sources/kernel/)
- [Override de reglas](https://falco.org/docs/concepts/rules/overriding/) y [excepciones](https://falco.org/docs/concepts/rules/exceptions/)
- [Reglas oficiales](https://github.com/falcosecurity/rules)
- [Charts oficiales](https://github.com/falcosecurity/charts)
- [Falcosidekick 2.35.1](https://github.com/falcosecurity/falcosidekick/tree/2.35.1)
