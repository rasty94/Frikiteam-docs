---
title: "Reinstalar la Raspberry Pi sin acordarte de nada, con DietPi"
description: "Deja escrita en dietpi.txt la red, la clave SSH y el software de tu placa, y el primer arranque se configura solo. Con las advertencias sobre logs y copias."
updated: 2026-12-26
---

Tienes una Raspberry Pi que hace una sola cosa, resolver el DNS de casa. La montaste una tarde: imagen estándar, IP fija, cuatro paquetes, algún retoque en SSH. Un año después la SD empieza a dar errores de lectura y, al reinstalar, descubres que no recuerdas la mitad de los pasos.

[DietPi](https://dietpi.com/docs/) resuelve eso de una forma muy simple. Es un Debian recortado, con imágenes para muchas placas y para x86, en el que todo el primer arranque se puede dejar escrito en un fichero de texto, `dietpi.txt`, antes de meter la tarjeta. Si guardas ese fichero, reinstalar es flashear, copiarlo y enchufar.

Uso DietPi en el homelab en muchas instalaciones, tanto en Raspberry Pi como en máquinas virtuales x86. Sigue siendo Debian, así que `apt` y systemd funcionan como siempre. La [versión 10.10](https://github.com/MichaIng/DietPi/releases/tag/v10.10) salió el 25 de diciembre de 2026.

## La receta

Descarga la imagen de tu placa desde [dietpi.com](https://dietpi.com/#download) y flashéala. Antes de expulsar la tarjeta, abre `dietpi.txt`, que en la Raspberry Pi está en la partición de arranque, y cambia estas líneas:

```bash
# /boot/dietpi.txt (solo las líneas que cambias)
AUTO_SETUP_LOCALE=es_ES.UTF-8
AUTO_SETUP_KEYBOARD_LAYOUT=es
AUTO_SETUP_TIMEZONE=Europe/Madrid

AUTO_SETUP_NET_USESTATIC=1
AUTO_SETUP_NET_STATIC_IP=192.168.1.53/24
AUTO_SETUP_NET_STATIC_GATEWAY=192.168.1.1
AUTO_SETUP_NET_STATIC_DNS=9.9.9.9 149.112.112.112
AUTO_SETUP_NET_HOSTNAME=dns01

AUTO_SETUP_GLOBAL_PASSWORD=UnaContraseñaLargaDeVerdad
AUTO_SETUP_SSH_SERVER_INDEX=-2
AUTO_SETUP_SSH_PUBKEY=ssh-ed25519 AAAA... antonio@portatil
SOFTWARE_DISABLE_SSH_PASSWORD_LOGINS=1

AUTO_SETUP_INSTALL_SOFTWARE_ID=adguardhome
AUTO_SETUP_AUTOMATED=1
```

El último bloque es el que instala el servicio. Desde la versión 10.8 los programas se piden por nombre (`adguardhome`, `pihole`, `docker`), así que si un tutorial te manda poner un número, es antiguo. Puedes poner varios separados por espacios, y `dietpi-software list` enseña todos.

Sobre SSH: DietPi trae Dropbear, que es más ligero. Si solo necesitas SFTP, desde la 10.10 `-3` se lo añade a Dropbear. Con `-2` pides OpenSSH, que yo elegiría si ya tienes una configuración común para tus servidores. La clave va a `root` y al usuario `dietpi`, y las contraseñas por SSH quedan desactivadas, así que revisa que la clave esté bien pegada antes de arrancar.

Si no activas nada de esto, la máquina sale a la red con `root` y contraseña `dietpi`. Cambia la contraseña global siempre antes de usar el modo automático. Y guarda el fichero en Git **sin ella**: la rellenas al copiarlo a la tarjeta.

Las opciones `AUTO_SETUP_*` se leen una sola vez. Si editas el fichero después del primer arranque, no pasa nada: hay que volver a flashear.

## Los logs que desaparecen

DietPi guarda `/var/log` en memoria y lo vacía cada hora. Es la razón principal por la que una SD le dura más, y también la razón por la que un día buscarás el log de ayer y no estará. Con `AUTO_SETUP_LOGGING_INDEX=-2` se copian a `/root/log_file_storage` antes de cada vaciado; con `-3` van a disco como en un Debian normal. Para un DNS de casa me quedaría con el valor por defecto. Si necesitas rastro de verdad, envía los logs a otra máquina.

## Copias y actualizaciones

`dietpi-backup` copia el sistema con rsync y lo restaura. Hay tres cosas que conviene saber antes de confiar en él. El destino tiene que ser un sistema de ficheros Linux (ext4 o NFS), porque en Samba se pierden los permisos. Para los servicios mientras copia, incluido tu DNS. Y si tienes los datos de usuario en otro disco, los excluye por defecto. Una copia en un USB pegado a la placa tampoco te salva de un robo o de un incendio.

Al actualizar hay dos cosas distintas. `dietpi-update` actualiza DietPi y no se aplica solo; léete las notas de la versión antes de lanzarlo. Los paquetes de Debian van con APT, y si quieres automatizar solo los parches de seguridad, [unattended-upgrades](unattended_upgrades.md) te da más control que la opción de DietPi.

## Cuándo no lo usaría

En una máquina que hace diez cosas acabas mezclando lo que instaló DietPi con lo que pusiste a mano, y la gracia se pierde. Si ya gestionas todo con Ansible y cloud-init, un Debian limpio encaja mejor. En cambio, para una placa o una VM con uno o dos servicios, me parece la forma más barata de tener la instalación documentada.

Las claves de `dietpi.txt` están contrastadas con el fichero del proyecto, sin una instalación hecha para este texto.

## Para seguir

- [La página completa de DietPi](https://docs.frikiteam.es/doc/linux/dietpi/): Wi-Fi, x86 y Proxmox, mover el sistema a un SSD y fallos habituales.
- [Seguridad SSH](ssh_security.md) si vas a exponer esa máquina.
