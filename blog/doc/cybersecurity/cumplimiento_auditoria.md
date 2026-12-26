---
title: "Auditoría sin carreras: que tus servidores generen solos la prueba"
description: "Un escaneo con OpenSCAP fechado, repetido cada mes y guardado donde nadie lo pueda retocar."
updated: 2026-12-26
---

El auditor pide ver cómo estaba configurado producción en marzo. Has hecho el trabajo: SSH endurecido, cortafuegos, parches. Lo que no tienes es nada de marzo, y entrar hoy por SSH a enseñarlo no contesta la pregunta.

La salida es poco heroica. Un proceso automático que, cada cierto tiempo, mida cada máquina contra una lista de reglas con nombre y guarde el resultado con su fecha. Para la parte de configuración del sistema, eso lo hace [OpenSCAP](https://www.open-scap.org/).

## Qué pide de verdad una auditoría

Conviene separar tres cosas. Está el control, lo que la norma quiere («solo entra quien debe»). Está la implementación, lo que haces para cumplirlo. Y está la evidencia, lo que enseñas para probar que se ha estado haciendo. Lo tercero es lo que suele faltar.

Ni el RGPD ni ISO 27001 traen un `sshd_config` obligatorio, y no existe un perfil de escaneo que se llame así. Tú eliges un perfil técnico, como los de CIS o ANSSI, y explicas qué controles cubre. Qué te exige la norma en tu caso es cosa de tu asesoría y de tu auditor, no de una herramienta.

## El primer escaneo

En RHEL, Rocky o AlmaLinux 9:

```bash
sudo dnf install -y openscap-scanner scap-security-guide

DS=/usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml
oscap info "$DS"    # qué perfiles trae
```

El contenido va en un fichero por distribución. Usar el de otra da un informe lleno de reglas no aplicables que asusta y no significa nada. En Debian y Ubuntu cambian los paquetes y los perfiles disponibles, así que mira `oscap info` antes de dar por hecho que hay uno CIS.

Ahora el escaneo, con la fecha en el nombre:

```bash
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
sudo mkdir -p /var/evidence

sudo oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_cis \
  --results-arf /var/evidence/$(hostname)-$STAMP-arf.xml \
  --report      /var/evidence/$(hostname)-$STAMP.html \
  "$DS"
```

El HTML es para leerlo tú y el ARF es lo que se archiva. No te alarmes si el comando termina con código 2: significa que alguna regla no pasó, que es lo normal la primera vez. El 1 sí es un error de ejecución.

## Arreglar sin dejarte fuera

`oscap` puede corregir sobre la marcha con `--remediate`. No lo hagas en una máquina que importe: puede endurecer SSH y dejarte sin acceso, o parar un servicio que estaba en uso.

Es preferible que genere un playbook, leerlo y ensayarlo:

```bash
oscap xccdf generate fix --fix-type ansible \
  --profile xccdf_org.ssgproject.content_profile_cis \
  --output remediar.yml "$DS"

ansible-playbook -i inventario.ini remediar.yml --check --diff
```

Aplica por partes, primero en una máquina desechable, y vuelve a escanear después. Ese segundo informe es la prueba de que el arreglo funcionó.

Habrá reglas que no puedas cumplir. Decláralas como excepción en un fichero de *tailoring*, con el motivo, quién la aprobó y hasta cuándo. Un fallo explicado se defiende; cuarenta fallos sin una línea al lado, no.

## Que no dependa de tu memoria

Si alguien tiene que acordarse de lanzarlo, el mes de más lío no se lanzará. Ponlo en un temporizador de systemd o en tu CI, una vez al mes, y saca los informes de la máquina.

El destino importa tanto como el escaneo. Si quien administra el servidor puede reescribir los informes sobre ese servidor, valen poco. Un bucket con [S3 Object Lock en modo compliance](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) impide borrarlos o sobrescribirlos durante el plazo que fijes, también a la cuenta raíz. Por eso mismo, prueba con un plazo corto antes de poner años.

Los comandos de esta página están contrastados con la documentación, sin ejecutar sobre un host real.

## Para seguir

Empieza ya, aunque el informe salga feo: el histórico es lo único que no se puede fabricar después. La [página completa de cumplimiento](https://docs.frikiteam.es/doc/cybersecurity/cumplimiento_auditoria/) cubre RGPD en la infraestructura, accesos con auditd, retención de logs y la lista previa a la auditoría. Para aplicar los controles en sí, [hardening de Linux](hardening_linux.md).
