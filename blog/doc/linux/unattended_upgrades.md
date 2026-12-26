---
title: "Actualizaciones automáticas en Debian sin llevarte sorpresas"
description: "Qué instala unattended-upgrades en Debian 13, qué conviene dejar fuera y cómo programar el reinicio para que un parche de seguridad no espere semanas."
updated: 2026-12-26
---

Tienes un servidor en casa con Debian que funciona, y precisamente por eso llevas semanas sin entrar. Mientras tanto han salido parches de OpenSSL o de OpenSSH, y ahí siguen, en el repositorio, esperando a que alguien escriba `apt upgrade`.

Meter un `apt upgrade -y` en un cron parece la salida rápida y es mala idea: actualiza cualquier cosa de cualquier repositorio que tengas y no te avisa si se queda a medias. Para esto Debian tiene `unattended-upgrades`, que instala solo lo que viene de los orígenes que autorices, deja fuera los paquetes que le digas y apunta en un log cada decisión.

Lo que sigue está contrastado con los ficheros de Debian 13 (trixie) y su documentación, sin probar en una máquina.

## Activarlo

```bash
sudo apt install unattended-upgrades
sudo dpkg-reconfigure -plow unattended-upgrades
```

Responde que sí a la pregunta. Eso escribe `/etc/apt/apt.conf.d/20auto-upgrades`, que es el interruptor: sin ese fichero, los timers de APT se ejecutan y no actualizan nada.

```text
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
```

## Qué va a instalar

Con la [configuración de fábrica](https://sources.debian.org/src/unattended-upgrades/2.12/data/50unattended-upgrades.Debian/) entran las actualizaciones de `trixie-security` y las de la propia `trixie`, que solo cambia en cada revisión menor (13.1, 13.2…). Quedan fuera `trixie-updates`, backports y todo lo de terceros, como Docker o Grafana. Tampoco te subirá nunca a la siguiente versión de Debian.

Para casi cualquier servidor casero ese reparto está bien y yo no lo ampliaría. Cada repositorio de terceros que añadas es software que se actualiza de madrugada sin que hayas leído qué cambia.

## Qué dejaría fuera

Las bases de datos, para empezar. Una versión menor de PostgreSQL o MariaDB suele ser segura, pero el paquete puede reiniciar el servicio en mitad de la noche. No toques el `50unattended-upgrades` del paquete, porque en cada actualización te preguntará qué hacer con tus cambios. Crea un fichero que se lea después:

```text
// /etc/apt/apt.conf.d/52unattended-upgrades-local
Unattended-Upgrade::Package-Blacklist {
    "postgresql-";
    "mariadb-";
};
```

Son expresiones regulares de Python que se comparan desde el principio del nombre. Esos paquetes seguirán saliendo en `apt list --upgradable` y los actualizas tú, con una copia reciente a mano.

El otro caso es un host de Proxmox VE. Proxmox pide actualizar con `apt full-upgrade` ([guía de administración](https://pve.proxmox.com/pve-docs/pve-admin-guide.html)), y su repositorio ya queda fuera por defecto. Déjalo así y no actives el reinicio automático: reiniciar el host es reiniciar todas las máquinas virtuales.

## El reinicio

Un kernel nuevo no protege de nada hasta que se arranca con él. Si el equipo puede caerse unos minutos de madrugada, añade al mismo fichero:

```text
Unattended-Upgrade::Automatic-Reboot "true";
Unattended-Upgrade::Automatic-Reboot-Time "05:00";
```

Reinicia sin preguntar, también con sesiones abiertas. Si no quieres eso, pon `Automatic-Reboot-WithUsers` a `"false"`. Un reinicio ya programado se cancela con `sudo shutdown -c`.

De fábrica, la instalación arranca entre las 06:00 y las 07:00, así que un reinicio a las 05:00 quedaría para el día siguiente. Adelanta el timer con `sudo systemctl edit apt-daily-upgrade.timer`:

```ini
[Timer]
OnCalendar=
OnCalendar=04:00
RandomizedDelaySec=15m
```

La línea `OnCalendar=` vacía borra la hora original. Sin ella tendrías dos disparos.

## Comprobar que hace lo que crees

Antes de fiarte, simula una pasada:

```bash
sudo unattended-upgrade --dry-run --debug
```

Verás los orígenes permitidos, la lista negra y lo que decide con cada paquete, sin instalar nada. Cuando ya funcione de verdad, el historial queda en `/var/log/unattended-upgrades/unattended-upgrades.log`, y `apt-config dump | grep Unattended-Upgrade` te enseña la configuración combinada de todos los ficheros, que es la que manda.

Queda que te enteres cuando algo falle. Estas dos líneas envían un correo solo en caso de error:

```text
Unattended-Upgrade::Mail "root";
Unattended-Upgrade::MailReport "only-on-error";
```

El matiz importante: hace falta un `/usr/bin/mail` o un `sendmail` capaz de sacar el mensaje fuera del equipo. Un correo a un `root` local que nadie lee es lo mismo que ningún aviso.

Y una cosa que suele pillar por sorpresa. Actualizar una biblioteca no reinicia los servicios que la tienen cargada. Si instalas `needrestart`, cuando corre sin terminal se limita a listarlos. Puedes consultarlo cuando quieras con `sudo needrestart -r l` y decidir tú qué reiniciar.

## Para seguir

- [La página completa](https://docs.frikiteam.es/doc/linux/unattended_upgrades/), con los orígenes de terceros, needrestart en automático y los fallos habituales.
- [Seguridad SSH](ssh_security.md), la otra mitad de un servidor que dejas solo.
