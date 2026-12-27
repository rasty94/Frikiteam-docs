---
title: "Ha saltado la alerta: la primera hora sin destruir las pruebas"
description: "Qué hacer, y en qué orden, cuando hay indicios de un intruso: decidir si es real, capturar la memoria, aislar sin apagar y revocar accesos."
updated: 2026-12-26
---

Son las 03:14 y Falco avisa de que alguien ha abierto una shell dentro de un pod de producción. El primer impulso es borrar el pod o reiniciar la máquina. Con eso te cargas casi todo lo que te permitiría saber cómo entró. A mí me han tocado sobre todo caídas de servidor, problemas de almacenamiento y consumo excesivo de recursos.

## Primero, ¿es real?

Lee qué regla ha disparado y no solo el título. Cruza la hora con los despliegues y las ventanas de mantenimiento: a veces es un compañero depurando. Mira desde dónde viene la conexión y si se repite.

Si dudas entre dos niveles de gravedad, quédate con el alto. Bajarlo cuando tengas más datos es fácil.

Y que una sola persona mande. No tiene que ser quien teclea: decide, apunta y avisa. Abrid un canal para el incidente y escribid ahí todo, con la hora. Si sospecháis que el atacante puede leer vuestro chat, usad otro medio.

## Antes de tocar nada, la memoria

En la RAM hay cosas que no están en el disco: procesos cuyo ejecutable ya se borró, conexiones abiertas, claves en claro. Y cambia cada segundo. En Linux, [AVML](https://github.com/microsoft/avml) la vuelca sin compilar módulos:

```bash
sudo ./avml /evidencia/INC-42-mem.lime
sha256sum /evidencia/INC-42-mem.lime | tee /evidencia/INC-42-mem.sha256
```

Escribe el volcado en un disco externo o remoto si puedes, para no pisar datos del disco afectado. Después, snapshot del disco, desde la nube o el hipervisor. Anota qué has recogido, quién, cuándo y su hash. Si esto acaba en el seguro o en un juzgado, esa hoja es lo que hace que la prueba valga.

## Aislar no es apagar

Corta la red y deja la máquina encendida. En Kubernetes, quita al pod la etiqueta que usa el Service: deja de recibir tráfico, el ReplicaSet crea uno sano y el sospechoso sigue ahí para estudiarlo.

```bash
kubectl logs payments-7d9f-x2k4 -n prod --timestamps > pod.log
kubectl label pod payments-7d9f-x2k4 -n prod app- quarantine=INC-42 --overwrite
kubectl apply -f quarantine-netpol.yaml
```

```yaml
# quarantine-netpol.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine
  namespace: prod
spec:
  podSelector:
    matchLabels:
      quarantine: INC-42
  policyTypes: [Ingress, Egress]
```

Aquí hay tres trampas. Las políticas [se suman](https://kubernetes.io/docs/concepts/services-networking/network-policies/): si otra del namespace permite tráfico a todos los pods, el tuyo lo conserva. Las conexiones que ya estaban abiertas pueden seguir vivas, según el plugin de red. Y si el plugin no aplica NetworkPolicy, el YAML se acepta y no hace nada. Compruébalo desde un pod de prueba con la misma etiqueta, contra una IP que antes respondiera.

En el nodo, `kubectl cordon` para que no entren cargas nuevas. Deja el `drain` para después: mueve cosas, y puedes estar repartiendo el problema.

## Revocar en el orden correcto

Primero las sesiones vivas, luego los secretos. Cambiar una contraseña no echa a quien ya está dentro.

En AWS hay que desactivar la clave y además denegar las credenciales temporales emitidas antes de ahora. En Kubernetes, un token de ServiceAccount de corta duración [no se puede revocar suelto](https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/): se borra y se vuelve a crear la ServiceAccount, después de guardar su YAML. Y rota todo lo que la credencial comprometida pudiera leer, además de la propia credencial.

Si la clave se ha filtrado en un repositorio que ha sido público, limpiar el historial de Git no sirve de nada. Revoca y revisa en los registros para qué se usó.

## Antes de que pase la hora

Pregúntate si hay datos personales afectados. El RGPD da [72 horas desde que lo sabes](https://eur-lex.europa.eu/eli/reg/2016/679/oj) para notificar a la autoridad, salvo que sea improbable que haya riesgo para las personas. Esa decisión no la tomes solo desde la consola: avisa a quien lleve lo legal.

Exporta los registros que rotan pronto, informa a dirección aunque sea con tres líneas y di cuándo será la siguiente actualización. Si va para largo, organiza relevos.

El servicio levantado no cierra el incidente. Falta saber por dónde entró, quitar toda la persistencia y reconstruir desde una imagen limpia. Si restauras una copia, que sea anterior a la intrusión.

Nada de esto se improvisa bien a las tres de la mañana. Escribe hoy quién manda, dónde se guardan las pruebas y cómo se aísla un pod, y ensáyalo una vez con calma.

Ensaya los comandos en un laboratorio antes de necesitarlos.

## Para seguir

- [El playbook completo](https://docs.frikiteam.es/doc/cybersecurity/respuesta_incidentes/), con TheHive, MISP, post-mortem y tres escenarios paso a paso
- [Forense digital en Linux](forense_digital.md)
