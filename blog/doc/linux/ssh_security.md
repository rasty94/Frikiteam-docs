---
title: "Abrir SSH sin regalar el servidor ni quedarte fuera"
description: "Claves ed25519, contraseñas desactivadas, comprobación de la configuración efectiva y fail2ban en Debian, en el orden que evita perder el acceso."
updated: 2026-12-26
---

Abres el puerto 22 en el router para llegar a tu servidor desde fuera. En pocas horas el log de autenticación se llena de intentos como `root`, `admin` y `ubuntu` desde medio mundo. Con una contraseña débil es cuestión de tiempo.

Arreglarlo lleva un rato. El peligro es otro: un error en `sshd_config` te deja fuera a ti. Por eso el orden importa, y antes de empezar conviene tener **una sesión SSH abierta** que no cierres y otra forma de entrar (la consola del hipervisor o una pantalla).

## Antes de nada, ¿hace falta exponerlo?

Si solo entras tú, lo mejor es no abrir SSH a internet y llegar por una VPN como [WireGuard](wireguard.md). Cuando hay varios equipos detrás, deja accesible uno solo y salta desde él. Lo que sigue vale en los tres casos.

## Primero la clave

En tu portátil, una clave ed25519 con passphrase, y la copias al servidor:

```bash
ssh-keygen -t ed25519 -C "antonio@portatil-2026"
ssh-copy-id -i ~/.ssh/id_ed25519.pub usuario@servidor
```

Con `ssh-add` la passphrase se teclea una vez por sesión. Comprueba ahora que entras con la clave. Desactivar las contraseñas antes de verificarlo es la forma clásica de quedarse fuera.

## Después, cerrar las contraseñas

En lugar de editar el fichero principal, crea `/etc/ssh/sshd_config.d/10-hardening.conf`:

```bash
PermitRootLogin no
PubkeyAuthentication yes
PasswordAuthentication no
KbdInteractiveAuthentication no
AllowUsers antonio deploy
MaxAuthTries 3
LoginGraceTime 30
X11Forwarding no
```

`AllowUsers` es una lista blanca: cambia los nombres por los tuyos, porque quien no esté no entra aunque tenga clave. `KbdInteractiveAuthentication` se desactiva porque en algunas configuraciones de PAM vuelve a abrir la puerta a las contraseñas.

El número `10` del nombre tiene su motivo. En `sshd_config` [gana el primer valor que se lee](https://man.openbsd.org/sshd_config), al revés de lo que se suele suponer. Si otro fragmento anterior dice `PasswordAuthentication yes`, tu línea se ignora sin avisar. Así que no des por bueno lo que escribiste: pregunta al servidor qué va a aplicar.

```bash
sudo sshd -t
sudo sshd -T | grep -E 'passwordauthentication|permitrootlogin|allowusers'
sudo systemctl reload ssh
```

`sshd -t` valida la sintaxis y `sshd -T` enseña los valores efectivos. En la familia RHEL la unidad se llama `sshd`. Ahora abre **una segunda terminal** y entra. Solo cuando funcione, cierra la primera.

Cambiar el puerto quita ruido de los logs, pero no frena a quien te busque a ti. No sustituye a nada de lo anterior.

## Fail2ban, como red de seguridad

Sin contraseñas, la fuerza bruta ya no tiene nada que adivinar. Fail2ban sigue sirviendo para cortar a quien insiste:

```bash
sudo apt install fail2ban
```

En Debian 13 la cárcel de SSH [viene activada y lee del journal](https://sources.debian.org/src/fail2ban/1.1.0-8/debian/debian-files/jail.d_defaults-debian.conf/), así que muchas guías que te hacen apuntar a `/var/log/auth.log` sobran. Lo que sí pondría es tu red en la lista de excepciones, para no banearte tú, en `/etc/fail2ban/jail.local`:

```ini
[sshd]
maxretry = 3
bantime = 3600
ignoreip = 127.0.0.1/8 ::1 192.168.1.0/24
```

```bash
sudo systemctl restart fail2ban
sudo fail2ban-client status sshd
```

El segundo comando lista las IP baneadas. Si has cambiado el puerto de SSH, añade `port` con el nuevo.

## Las claves que envejecen

Un servidor endurecido hoy se afloja con el tiempo por `authorized_keys`: la clave del portátil que vendiste, la del script que ya no existe. Usa una clave por dispositivo, con un comentario que la identifique, y borra la que se pierda. Las de scripts y CI merecen su propia clave, limitada con `restrict`, `from=` o `command=` para que, si se filtra, sirva para una sola cosa.

Cuando ya son muchos usuarios o muchos equipos, podar ficheros a mano deja de ser viable y ahí entran los certificados SSH, que caducan solos.

## Para seguir

- [La página completa de SSH](https://docs.frikiteam.es/doc/linux/ssh_security/): `Match`, jump hosts, certificados y tabla de fallos.
- [Qué cerrar en un servidor recién instalado](../cybersecurity/hardening_linux.md), porque SSH es solo una de las puertas.
- [Vuelta atrás automática](vuelta_atras_automatica.md), para cambios remotos que pueden dejarte fuera.
