---
title: "Vigila un servidor Linux con Falco sin acabar silenciándolo"
description: "Instalar Falco en Debian o Ubuntu, comprobar que salta, escribir una regla propia y recortar el ruido sin tocar las reglas de fábrica."
updated: 2026-12-27
---

Tienes un servidor con unos cuantos contenedores. El firewall está puesto, las actualizaciones al día y las métricas en verde. Si mañana un proceso lee `/etc/shadow` o alguien cambia la configuración dentro de un contenedor, ¿cómo te enteras?

[Falco](https://falco.org/docs/) responde a eso mirando las llamadas al sistema, es decir, lo que cada proceso le pide al kernel, y comparándolas con reglas. Ve el host y sus contenedores porque comparten kernel. No bloquea nada ni busca vulnerabilidades: avisa de que algo está pasando.

## Instalarlo y verlo saltar

Necesitas un kernel con BTF, normalmente 5.8 o posterior, para usar el driver [`modern_ebpf`](https://falco.org/docs/concepts/event-sources/kernel/), que viene incluido y no hay que compilar. En Debian o Ubuntu, con el [repositorio oficial](https://falco.org/docs/setup/packages/):

```bash
curl -fsSL https://falco.org/repo/falcosecurity-packages.asc | \
  sudo gpg --dearmor -o /usr/share/keyrings/falco-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/falco-archive-keyring.gpg] https://download.falco.org/packages/deb stable main" | \
  sudo tee /etc/apt/sources.list.d/falcosecurity.list
sudo apt-get update
sudo FALCO_FRONTEND=noninteractive FALCO_DRIVER_CHOICE=modern_ebpf apt-get install -y falco
```

Antes de escribir nada, provoca una alerta:

```bash
sudo cat /etc/shadow > /dev/null
sudo journalctl -u falco-modern-bpf.service --since "2 minutes ago" | grep -i sensitive
```

Deberías ver la regla `Read sensitive file untrusted`, una de las que vienen de serie. Si no aparece, no sigas: revisa primero que el servicio esté arrancado.

## Tu primera regla

Lo interesante llega cuando le cuentas qué es raro en tu máquina. Un buen candidato es que algo dentro de un contenedor escriba en `/etc`. Guarda esto en `/etc/falco/rules.d/propias.yaml`:

```yaml
- rule: Write below etc in container
  desc: A container process opened a file under /etc for writing
  condition: open_write and container and fd.name startswith /etc/
  exceptions:
    - name: expected_writer
      fields: [container.image.repository, proc.name]
  output: Write below /etc in a container | file=%fd.name process=%proc.name image=%container.image.repository
  priority: WARNING
```

`open_write` y `container` son macros definidas en las reglas de fábrica, así que al validar hay que cargar los dos ficheros:

```bash
sudo falco -V /etc/falco/falco_rules.yaml -V /etc/falco/rules.d/propias.yaml
```

Para probarla, `docker run --rm alpine sh -c 'echo test >> /etc/motd'`. Ten presente que Falco, por defecto, se queda con la primera regla que coincide con un evento, y las de fábrica se cargan antes que las tuyas.

## El ruido

Aquí se decide si la herramienta sobrevive. Algún contenedor escribirá en `/etc` al arrancar porque así está hecha la imagen, y si cada reinicio te manda un aviso acabarás silenciando el canal.

La tentación es editar `falco_rules.yaml` o apagar la regla. Lo primero se pierde en la siguiente actualización; lo segundo te deja sin ver el caso que importaba. Añade en tu fichero, debajo de la regla, una excepción para esa imagen y ese proceso:

```yaml
- rule: Write below etc in container
  exceptions:
    - name: expected_writer
      values:
        - [docker.io/library/nginx, sed]
  override:
    exceptions: append
```

El mismo mecanismo de [`override`](https://falco.org/docs/concepts/rules/overriding/) sirve para las reglas de serie, sin tocar su fichero. Yo dejaría pasar unos días leyendo lo que salta antes de conectar ninguna notificación, y solo enviaría fuera lo que sea `warning` o más.

## Que salga del servidor

Un aviso en el journal no lo lee nadie, y quien consiga ser root puede borrarlo. [Falcosidekick](https://github.com/falcosecurity/falcosidekick) recibe los eventos de Falco por HTTP y los reenvía a Telegram, Slack, Alertmanager y otros destinos. Se arranca como contenedor y en Falco se activan `json_output` y `http_output`; la configuración completa está en la documentación.

Hay casos en los que yo no lo instalaría. Si nadie va a mirar las alertas, o no sabes qué harías al recibir una, es trabajo sin retorno. Si todavía tienes SSH con contraseña o paquetes sin parchear, empieza por ahí. Y si lo que buscas es correlacionar inicios de sesión y cambios de ficheros en muchas máquinas, mira antes un SIEM.

## Para seguir

La [página completa de Falco](https://docs.frikiteam.es/doc/cybersecurity/falco/) tiene el despliegue en Kubernetes, Telegram paso a paso y las averías habituales. Si lo tuyo es un clúster, empieza por [detectar una shell dentro de un contenedor](monitoreo_seguridad.md).
