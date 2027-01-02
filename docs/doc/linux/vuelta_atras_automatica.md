---
title: "Vuelta atrás automática: cambiar el firewall o SSH sin quedarte fuera"
description: "Un temporizador de systemd que deshace un cambio de firewall o de SSH si no lo cancelas a tiempo. Probado en Ubuntu 26.04 y Rocky Linux 10."
keywords: "systemd-run, vuelta atrás, rollback, temporizador, timer, AccuracySec, OnBootSec, nftables, firewalld, ssh, quedarse fuera, acceso remoto, restorecon, selinux"
tags: ['linux', 'systemd', 'firewall', 'hardening']
updated: 2027-01-02
difficulty: intermediate
estimated_time: 25 min
category: Linux
status: published
last_reviewed: 2026-12-13
prerequisites:
  - "Una máquina Linux con systemd a la que llegas por SSH, con permisos de sudo"
  - "Una consola alternativa (web, KVM o rescate) por si todo lo demás falla"
  - "[Systemd](systemd.md): units y timers"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Vuelta atrás automática: cambiar el firewall o SSH sin quedarte fuera

## El problema

Vas a tocar el firewall o la configuración de SSH de una máquina a la que solo llegas por SSH. Si te equivocas en una regla, la próxima conexión no entra y tu única salida es la consola del proveedor, si la tiene. Y muchas veces no te das cuenta en el momento, porque la sesión que tienes abierta sigue funcionando.

Lo que hago es dejarle a systemd un encargo antes de cada cambio: «dentro de 5 minutos, deja la máquina como estaba». Si el cambio sale bien, cancelo el encargo. Si me he quedado fuera, espero a que pasen los 5 minutos y vuelvo a entrar. La usé en cada paso al montar [SSH invisible con port knocking y SPA](../cybersecurity/port_knocking.md), en Ubuntu y en [Rocky Linux](../cybersecurity/port_knocking_rhel.md), pero sirve para cualquier cambio arriesgado en remoto, y por eso tiene página propia.

!!! note "Dónde se ha probado"
    Todo lo que hay aquí se ha probado el 13/12/2026 en un VPS con **Ubuntu 26.04.1** (systemd 259, nftables 1.1.6) y en otro con **Rocky Linux 10.3** (systemd 257, firewalld 2.4.3, nftables 1.1.5, SELinux en `Enforcing`). Las dos máquinas eran instancias de [SOAX](https://airetech.es/cloud/publica/computacion/), mi proveedor cloud de confianza. Las IPs de los ejemplos son de documentación (`203.0.113.10` el servidor, `198.51.100.7` tu casa).

    Los scripts que guardan y restauran cambiaron el 01/01/2027 y el 02/01/2027, para que un fallo al guardar o una foto dañada no dejen el servidor sin cortafuegos ni sin la configuración de SSH. La versión actual se probó el 02/01/2027 en contenedores Docker con systemd como PID 1, no en esos dos VPS: **Ubuntu 26.04.1** (systemd 259, nftables 1.1.6, OpenSSH 10.2p1) y **Rocky Linux 10.3** (systemd 257, firewalld 2.4.3, nftables 1.1.5, OpenSSH 9.9p1). Con reglas que olvidaban SSH, se volvió a entrar desde otro contenedor a los 302-303 s de armar los 5 minutos. La unit de rescate, reiniciando el contenedor (no la máquina), saltó en los dos a los 5 minutos y entonces se pudo entrar. No cubre SELinux en `Enforcing`, un arranque real de la máquina ni un VPS. Los tiempos que cuento más abajo son del 13/12/2026, con la versión anterior.

!!! warning "Si ya tenías estos scripts"
    Los anteriores al 02/01/2027 tienen fallos que pueden dejarte sin acceso. Vuelve a instalar `guardar-estado` y `restaurar-estado` y ejecuta `guardar-estado` una vez: los nuevos no leen los ficheros `.tar` de las fotos antiguas.

## 📋 Tabla de Contenidos

- [Cómo funciona](#como-funciona)
- [La versión mínima](#la-version-minima)
- [La prueba: unas reglas que olvidan SSH](#la-prueba-unas-reglas-que-olvidan-ssh)
- [La trampa de la sesión abierta](#la-trampa-de-la-sesion-abierta)
- [Guardar y restaurar el estado de verdad](#guardar-y-restaurar-el-estado-de-verdad)
- [Y si reinicias: una unit de rescate](#y-si-reinicias-una-unit-de-rescate)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Cómo funciona

`systemd-run` crea units transitorias: existen mientras la máquina esté encendida y no dejan ficheros en `/etc`. Con `--on-active=`, en lugar de ejecutar el comando en ese momento, crea un temporizador (`.timer`) y un servicio (`.service`) con el mismo nombre, y el temporizador lanza el servicio cuando pasa el tiempo.

Lo importante es quién lo ejecuta: systemd, no tu sesión. Si la conexión se corta o cierras la terminal, el temporizador sigue ahí y salta igual. Por eso sirve justo cuando más falta hace.

```mermaid
sequenceDiagram
    participant T as Tú (SSH)
    participant S as systemd
    participant M as Servidor
    T->>M: guarda el estado bueno
    T->>S: systemd-run --on-active=5min (restaurar)
    T->>M: cambio arriesgado
    T->>M: prueba desde una conexión NUEVA
    alt entras
        T->>S: systemctl stop vuelta-atras.timer
    else te has quedado fuera
        S->>M: a los 5 min, restaura el estado bueno
        T->>M: vuelves a entrar
    end
```

## La versión mínima

Si lo único que vas a tocar son las reglas de nftables, basta con esto:

```bash
# Antes del cambio: foto del estado bueno y temporizador de vuelta atrás
sudo sh -c '! systemctl is-active -q vuelta-atras.timer &&
  r=$(nft list ruleset) &&
  printf "flush ruleset\n%s\n" "$r" > /root/ruleset-bueno.nft.tmp &&
  nft -c -f /root/ruleset-bueno.nft.tmp &&
  mv /root/ruleset-bueno.nft.tmp /root/ruleset-bueno.nft' &&
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  nft -f /root/ruleset-bueno.nft
# Si no sale "Running timer as unit", no hay red: no cambies nada

# ...cambio arriesgado, y prueba desde OTRA terminal...

# Si entras: cancela
sudo systemctl stop vuelta-atras.timer
```

Cada pieza tiene su motivo:

- **`--unit=vuelta-atras`**: un nombre fijo, para cancelarlo sin tener que buscarlo. systemd crea `vuelta-atras.timer` y `vuelta-atras.service`.
- **`--on-active=5min`**: cuenta desde que lo armas. Cinco minutos dan para probar con calma desde otra terminal sin que la espera, si te has quedado fuera, se haga eterna.
- **`--timer-property=AccuracySec=1s`**: que salte cuando toca y no hasta un minuto después. Lo explico en la sección siguiente.
- **`flush ruleset` dentro del fichero**: lo que escribe `nft list ruleset` no empieza vaciando las reglas, así que cargarlo encima de las malas las sumaría. Con el vaciado dentro del fichero, `nft -f` lo hace todo en una sola transacción: si la carga falla, se quedan las reglas que había, nunca un cortafuegos vacío.
- **`sudo sh -c` y `&&`**: en `sudo nft list ruleset > /root/...`, la redirección la hace tu usuario, no root, y falla. Aquí la foto la escribe root, y el temporizador solo se arma si se guardó y `nft -c` la da por buena. Las reglas pasan antes por una variable: con el disco lleno, `nft list ruleset` deja el fichero cortado y termina sin error, y el corte puede caer donde `nft -c` lo da por bueno; `printf` sí falla.
- **`! systemctl is-active`**: si ya hay una vuelta atrás armada, no se toca nada. Repetir el bloque a mitad del cambio guardaría como bueno el estado malo.
- **Sin firewalld**: esta versión es para reglas gestionadas con `nft`. Con firewalld, usa los scripts de Rocky Linux de más abajo.

Para ver si sigue armado y cuánto le queda, `systemctl list-timers vuelta-atras.timer`.

## La prueba: unas reglas que olvidan SSH

Para comprobar que funciona de verdad, en Ubuntu armé la vuelta atrás a 90 s, esta vez sin `AccuracySec`, y cargué a propósito unas reglas que olvidaban el puerto de SSH. Las conexiones nuevas dejaron de entrar. El temporizador restauró las reglas buenas a los 94 s y volví a entrar sin pasar por la consola del proveedor. En el journal, los dos mensajes del script de restauración (empieza y termina) llevan la misma marca de tiempo: la restauración entera tardó menos de un segundo.

Esos 4 s de más son el motivo de `AccuracySec=1s`. Para despertar la máquina menos veces, systemd agrupa los temporizadores y, si no le dices otra cosa, se permite retrasar cada uno hasta un minuto (`AccuracySec=1min` por defecto, ver `man systemd.timer`). En una prueba de 90 s no importa; cuando estás fuera de tu servidor esperando a que vuelva, prefieres saber exactamente cuándo va a pasar.

## La trampa de la sesión abierta

Casi todos los firewalls aceptan el tráfico de las conexiones que ya existen: en nftables es la regla `ct state established,related accept`, y firewalld hace lo mismo de serie. Es lo correcto, pero tiene una consecuencia: **tu sesión SSH sigue viva aunque las reglas nuevas ya no dejen entrar a nadie más**, tú incluido en cuanto abras otra conexión.

Con SSH pasa algo parecido: reiniciar `sshd` o `ssh.socket` no corta las sesiones abiertas, así que la tuya no te avisa de que el puerto nuevo no escucha.

De ahí la regla: **prueba siempre desde una conexión nueva**, en otra terminal, y cancela el temporizador solo cuando esa conexión haya entrado. Si cancelas desde la sesión vieja porque «todo funciona», la red de seguridad desaparece justo cuando la necesitabas.

## Guardar y restaurar el estado de verdad

La versión mínima solo devuelve las reglas en vivo. Si el cambio toca también la configuración de SSH, los ficheros de firewalld o qué servicios están en marcha, hace falta guardar y restaurar más cosas. Para eso uso dos scripts: `guardar-estado` hace la foto del último estado bueno y `restaurar-estado` la devuelve. Los dos guardan su trabajo en `/root/estado-bueno` y dejan rastro en el journal con la etiqueta `vuelta-atras` (`journalctl -t vuelta-atras`).

Se instalan una vez:

```bash
sudo install -d -m 700 /root/estado-bueno
sudo install -m 755 guardar-estado restaurar-estado /usr/local/sbin/
```

Y cada cambio sigue el mismo ciclo:

```bash
sudo /usr/local/sbin/guardar-estado &&
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  /usr/local/sbin/restaurar-estado

# ...cambio, y prueba desde OTRA terminal...

sudo systemctl stop vuelta-atras.timer
sudo /usr/local/sbin/guardar-estado     # el estado nuevo pasa a ser el bueno
```

La ruta completa no es manía: en Rocky Linux y el resto de RHEL, el `secure_path` de `sudo` no incluye `/usr/local/sbin` y `sudo guardar-estado` no lo encuentra. En Ubuntu funcionaría sin ella, pero así el ciclo es igual en las dos.

### Ubuntu con nftables

`/usr/local/sbin/guardar-estado`:

```sh
#!/bin/sh
# Guarda el estado actual (SSH y nftables) como "último estado bueno".
set -eu
# Con la vuelta atrás armada no se rehace la foto: sería la del cambio a medias
if systemctl is-active -q vuelta-atras.timer; then echo "vuelta atrás armada: cancélala antes de guardar" >&2; exit 1; fi
B=/root/estado-bueno
tar -C /etc/ssh/sshd_config.d -czf "$B/sshd.d.tar.gz.tmp" .
# En una variable: con el disco lleno, nft deja el fichero a medias sin dar error; printf sí lo da
R=$(nft list ruleset)
printf 'flush ruleset\n%s\n' "$R" > "$B/ruleset.nft.tmp"
nft -c -f "$B/ruleset.nft.tmp"
: > "$B/services.tmp"
for s in knockd fwknop-server; do
  if systemctl is-active -q "$s"; then echo "$s" >> "$B/services.tmp"; fi
done
# Solo ahora se pisa la foto anterior
mv "$B/sshd.d.tar.gz.tmp" "$B/sshd.d.tar.gz"
mv "$B/ruleset.nft.tmp" "$B/ruleset.nft"
mv "$B/services.tmp" "$B/services"
logger -t vuelta-atras "foto guardada"
```

- **`set -eu`**: si algo falla al guardar, el script se para y no da por buena una foto que no se ha hecho.
- **`.tmp` y `mv` al final**: si guardar falla a medias, la foto anterior sigue entera. Por eso el ciclo encadena `guardar-estado &&`: sin foto nueva, no se arma nada ni se toca nada.
- **El `tar` comprimido (`-z`)**: al restaurar se comprueba con `tar -tzf` antes de borrar nada. Sin comprimir, un `tar` cortado puede pasar esa comprobación y dejar el directorio vacío; con gzip, falla.
- **Los drop-ins de SSH**: en `/etc/ssh/sshd_config.d` está el fichero del puerto. Se guarda el directorio entero.
- **`nft list ruleset`**: las reglas cargadas en ese momento, no `/etc/nftables.conf`. Lo que te protege es lo que está en vivo. Van a una variable antes que al fichero porque `nft` no avisa si el disco está lleno. Si convives con reglas de `iptables-nft` (las de Docker, por ejemplo), `nft -c` puede rechazar la foto con `unsupported xtables compat expression`: entonces no se arma nada.
- **Los servicios**: qué demonios estaban activos. Aquí son los de port knocking; cambia la lista por los tuyos.

`/usr/local/sbin/restaurar-estado`:

```sh
#!/bin/sh
# Vuelve al último estado bueno guardado por guardar-estado. Lo lanza un temporizador de systemd.
set -u
B=/root/estado-bueno
# Sin foto no se toca nada: restaurar a ciegas pararía servicios
[ -f "$B/services" ] || { logger -t vuelta-atras "no hay foto: no se restaura nada"; exit 1; }
logger -t vuelta-atras "restaurando el último estado bueno"
# 1. Firewall: primero, para no quedarse fuera aunque falle lo demás.
nft -f "$B/ruleset.nft"
# 2. SSH: los drop-ins de entonces, y el socket regenerado con su puerto.
if tar -tzf "$B/sshd.d.tar.gz" >/dev/null; then
  find /etc/ssh/sshd_config.d -mindepth 1 -delete
  tar -C /etc/ssh/sshd_config.d -xzf "$B/sshd.d.tar.gz"
fi
systemctl daemon-reload
systemctl restart ssh.socket
# 3. Demonios de knocking: solo los que estaban activos.
for s in knockd fwknop-server; do
  if grep -qx "$s" "$B/services" 2>/dev/null; then systemctl start "$s"; else systemctl stop "$s" 2>/dev/null; fi
done
logger -t vuelta-atras "restaurado"
```

- **`set -u` sin `-e`**: al revés que al guardar. Si un paso falla, el script sigue con los demás: mejor medio restaurado con el firewall bien que parado en el primer error.
- **El firewall va primero** porque es lo que casi siempre te deja fuera y lo más rápido de devolver. Si después falla algo de SSH, al menos el puerto bueno ya está abierto.
- **Las reglas se cargan a mano**, con `nft -f`, y no con `systemctl restart nftables`. El servicio cargaría `/etc/nftables.conf`, que puede ser justo el fichero que acabas de estropear; la foto es lo que funcionaba. Además, así no depende de que arranque ningún servicio.
- **SSH**: `find -mindepth 1 -delete` vacía el directorio sin borrarlo. Después, `daemon-reload` y `restart ssh.socket`, porque en Ubuntu quien escucha el puerto es `ssh.socket` y su puerto sale de la configuración de `sshd` a través de un generador (lo cuento en [el paso 1 de port knocking](../cybersecurity/port_knocking.md#paso-1-ssh-fuera-del-puerto-22)).
- **Los demonios**: arranca los que estaban activos en la foto y para los demás.

Un límite que conviene saber: esta foto no incluye `/etc/nftables.conf`. Si tu cambio editó ese fichero, la vuelta atrás devuelve las reglas buenas ahora, pero en el siguiente arranque se cargará el fichero. Si vas a editarlo, guarda tú una copia antes o añádelo a la foto.

### Rocky Linux con firewalld

En Rocky hay tres cosas más: firewalld guarda su configuración en `/etc/firewalld` y la recarga al reiniciarse, SSH es `sshd.service` en lugar de un socket, y SELinux exige que los ficheros restaurados tengan su contexto.

`/usr/local/sbin/guardar-estado`:

```sh
#!/bin/sh
# Guarda el estado actual (SSH, firewall, servicios) como "último estado bueno".
set -eu
# Con la vuelta atrás armada no se rehace la foto: sería la del cambio a medias
if systemctl is-active -q vuelta-atras.timer; then echo "vuelta atrás armada: cancélala antes de guardar" >&2; exit 1; fi
B=/root/estado-bueno
# Solo lo que exista: firewalld y nftables pueden no estar instalados todavía
set -- ssh/sshd_config.d
for f in firewalld sysconfig/nftables.conf; do
  if [ -e "/etc/$f" ]; then set -- "$@" "$f"; fi
done
tar -C /etc -czf "$B/etc.tar.gz.tmp" "$@"
# En una variable: con el disco lleno, nft deja el fichero a medias sin dar error; printf sí lo da
R=$(nft list ruleset)
printf 'flush ruleset\n%s\n' "$R" > "$B/ruleset.nft.tmp"
# Con firewalld en marcha, nft -c rechaza su tabla (es suya): solo se comprueba sin él
systemctl is-active -q firewalld || nft -c -f "$B/ruleset.nft.tmp"
: > "$B/services.tmp"
for s in firewalld nftables knockd fwknopd; do
  if systemctl is-active -q "$s"; then echo "$s" >> "$B/services.tmp"; fi
done
# Solo ahora se pisa la foto anterior
mv "$B/etc.tar.gz.tmp" "$B/etc.tar.gz"
mv "$B/ruleset.nft.tmp" "$B/ruleset.nft"
mv "$B/services.tmp" "$B/services"
logger -t vuelta-atras "foto guardada"
```

- **Un solo `tar` desde `/etc`** con SSH y, si existen, firewalld y la configuración de nftables. El bucle mira antes qué hay, así que el mismo script vale antes y después de instalar firewalld. Si `tar` falla (disco lleno, por ejemplo), el script se para y la foto anterior sigue entera.
- **`services.tmp`**: la lista se escribe aparte y sustituye a la anterior solo si todo ha ido bien. Incluye ahora los propios firewalls: si firewalld no estaba activo en la foto, restaurar también es pararlo.

`/usr/local/sbin/restaurar-estado`:

```sh
#!/bin/sh
# Vuelve al último estado bueno guardado por guardar-estado. Lo lanza un temporizador de systemd.
set -u
B=/root/estado-bueno
# Sin foto no se toca nada: restaurar a ciegas pararía servicios
[ -f "$B/services" ] || { logger -t vuelta-atras "no hay foto: no se restaura nada"; exit 1; }
logger -t vuelta-atras "restaurando el último estado bueno"
# 1. Firewall primero: la foto de reglas, cargada a mano, para no depender de que arranque ningún servicio.
nft -f "$B/ruleset.nft" || { grep -qx firewalld "$B/services" && nft flush ruleset; }
# 2. Ficheros: SSH, firewalld y nftables tal como estaban.
if tar -tzf "$B/etc.tar.gz" >/dev/null; then
  rm -rf /etc/ssh/sshd_config.d/* /etc/firewalld
  tar -C /etc -xzf "$B/etc.tar.gz"
fi
restorecon -R /etc/ssh/sshd_config.d /etc/firewalld 2>/dev/null
systemctl restart sshd
# 3. Servicios: los que estaban activos, y nada más. firewalld/nftables recargan su propia configuración.
for s in firewalld nftables knockd fwknopd; do
  if grep -qx "$s" "$B/services"; then systemctl restart "$s"; else systemctl stop "$s" 2>/dev/null; fi
done
logger -t vuelta-atras "restaurado"
```

- **Firewall primero, a mano**, por lo mismo que en Ubuntu. Aquí, además, hace de puente: cuando firewalld se reinicia en el paso 3, vuelve a escribir sus reglas a partir de los ficheros ya restaurados.
- **`|| { ... flush ruleset; }`**: la tabla de firewalld puede no dejarse cargar a mano. Solo en ese caso, y solo si firewalld estaba activo en la foto, se vacían las reglas: el paso 3 las reconstruye al reiniciarlo. Por eso, si firewalld está en marcha al restaurar, las tablas de nftables que hayas creado tú aparte no vuelven.
- **`rm -rf /etc/firewalld`** antes de extraer: si la foto se hizo sin firewalld, el directorio no vuelve; si se hizo con él, vuelve tal cual estaba, sin restos del cambio.
- **`restorecon`**: los ficheros que crea `tar` no tienen por qué llevar el contexto que espera la política de SELinux. `restorecon -R` se lo devuelve para que `sshd` y firewalld puedan leerlos en `Enforcing`. El `2>/dev/null` es para cuando `/etc/firewalld` no existe.
- **`systemctl restart sshd`**: aquí no hay socket ni generador.
- **Los servicios**: reinicia los que estaban activos, con lo que firewalld recarga su configuración restaurada, y para los demás.

## Y si reinicias: una unit de rescate

Los temporizadores de `systemd-run` no sobreviven a un reinicio. Y hay cosas que solo se comprueban reiniciando: que el firewall arranca solo, que el demonio de turno arranca solo, que la configuración que dejaste es la que se carga. Si algo de eso falla, tras el reinicio no hay temporizador que te salve.

Para eso uso una unit persistente, en `/etc/systemd/system`, con `OnBootSec=5min`: cinco minutos después de cada arranque abre el puerto de SSH a todo el mundo, salvo que antes hayas entrado y la hayas desactivado. Esta es la de Ubuntu, que usa la tabla `inet filtro` de [port knocking](../cybersecurity/port_knocking.md):

```ini
# /etc/systemd/system/rescate-arranque.service
[Unit]
Description=Rescate: abre SSH si nadie lo ha desactivado tras el arranque
After=nftables.service

[Service]
Type=oneshot
ExecStart=/usr/sbin/nft insert rule inet filtro input tcp dport 65022 accept
ExecStart=/usr/bin/logger -t rescate-arranque "65022 abierto a todos: el arranque no se confirmó"
```

```ini
# /etc/systemd/system/rescate-arranque.timer
[Unit]
Description=Rescate, 5 min después de arrancar

[Timer]
OnBootSec=5min
AccuracySec=1s

[Install]
WantedBy=timers.target
```

`insert` y no `add`: la regla se pone la primera de la cadena, antes de cualquier otra. En Rocky, el temporizador es el mismo y el servicio cambia de firewall:

```ini
# /etc/systemd/system/rescate-arranque.service (Rocky Linux)
[Unit]
Description=Rescate: abre SSH si nadie lo ha desactivado tras el arranque
After=firewalld.service

[Service]
Type=oneshot
ExecStart=/usr/bin/firewall-cmd --zone=public --add-port=65022/tcp
ExecStart=/usr/bin/logger -t rescate-arranque "65022 abierto a todos: el arranque no se confirmó"
```

`firewall-cmd` sin `--permanent` cambia solo la configuración en vivo: el puerto se vuelve a cerrar con el siguiente `--reload` o reinicio.

El flujo:

```bash
sudo systemctl daemon-reload
sudo systemctl enable rescate-arranque.timer
sudo systemctl reboot

# Al volver, y solo si has entrado por el camino normal:
sudo systemctl disable --now rescate-arranque.timer
journalctl -b -t rescate-arranque        # vacío: el rescate no ha saltado
```

Lo probé en las dos máquinas. En Ubuntu entré con SPA a las 10:05:41 UTC, con el rescate a 4 min 47 s de saltar: nftables y fwknop habían arrancado solos y `sshd` escuchaba en el 65022. En Rocky entré a las 11:15:04 UTC, a 4 min 37 s: firewalld, fwknopd y `sshd` activos y SELinux en `Enforcing`. En ninguna de las dos hizo falta el rescate. Al terminar, lo borré:

```bash
sudo rm /etc/systemd/system/rescate-arranque.service /etc/systemd/system/rescate-arranque.timer
sudo systemctl daemon-reload
```

Ten en cuenta el precio: si el arranque falla de verdad, a los 5 minutos el puerto de SSH queda abierto a todo Internet hasta que entres y lo arregles. Para una prueba de reinicio vale; no la dejes habilitada.

## Troubleshooting

| Síntoma | Causa | Comprobación |
|---|---|---|
| «Funciona» desde la sesión abierta, pero una conexión nueva no entra | La regla de conexiones establecidas mantiene viva tu sesión | Prueba desde otra terminal antes de cancelar el temporizador |
| La restauración llega varios segundos tarde, o hasta un minuto | `AccuracySec=1min` por defecto: systemd agrupa temporizadores | `--timer-property=AccuracySec=1s` |
| Tras un reinicio, el temporizador ya no está | Es transitorio: no sobrevive al reinicio | Unit persistente con `OnBootSec=` |
| `sudo` no encuentra los scripts (RHEL) | `secure_path` no incluye `/usr/local/sbin` | Llámalos con la ruta completa |
| No sabes si sigue armado | — | `systemctl list-timers vuelta-atras.timer` |
| Ubuntu: tras restaurar, el siguiente arranque vuelve a las reglas malas | La foto no incluye `/etc/nftables.conf` | Copia el fichero antes de editarlo o añádelo a la foto |
| Ubuntu: SSH restaurado pero escuchando en el puerto viejo | No se regeneró `ssh.socket` | `systemctl daemon-reload` y `systemctl restart ssh.socket` |

## Buenas prácticas

- **Arma antes de tocar, no después.** El momento de armar la vuelta atrás es cuando todavía funciona todo.
- **Un cambio por temporizador.** Si algo falla, sabes qué ha sido.
- **Prueba desde una conexión nueva antes de cancelar.** La sesión abierta no cuenta.
- **Foto nueva cuando el cambio sale bien.** Si no, la siguiente vuelta atrás te devuelve dos pasos atrás.
- **Ten la consola del proveedor igualmente.** La vuelta atrás no te salva si la máquina no arranca.
- **La unit de rescate, solo para la prueba.** Desactívala y bórrala en cuanto entres.

## Referencias

- `man systemd-run` (`--on-active`, `--timer-property`), `man systemd.timer` (`OnBootSec`, `AccuracySec`)
- `man nft`, `man firewall-cmd`, `man restorecon`
- [systemd-run](https://www.freedesktop.org/software/systemd/man/latest/systemd-run.html) · [systemd.timer](https://www.freedesktop.org/software/systemd/man/latest/systemd.timer.html), en freedesktop.org
- [Systemd](systemd.md) · [Seguridad SSH](ssh_security.md) · [SSH invisible con port knocking y SPA](../cybersecurity/port_knocking.md) · [Port knocking y SPA en Rocky Linux 10 y RHEL](../cybersecurity/port_knocking_rhel.md)
