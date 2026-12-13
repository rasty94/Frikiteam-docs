---
title: "Port knocking y SPA — SSH invisible con knockd y fwknop"
description: "Cerrar SSH a todo Internet y abrirlo solo para quien llama bien: puerto no estándar, nftables o firewalld, port knocking con knockd y Single Packet Authorization con fwknop, probado en Ubuntu 26.04 y Rocky Linux 10."
keywords: "port knocking, knockd, fwknop, spa, single packet authorization, nftables, firewalld, selinux, rocky linux, rhel, ssh, puerto ssh, ssh.socket, hardening"
tags: ['cybersecurity', 'firewall', 'hardening']
updated: 2026-12-13
difficulty: intermediate
estimated_time: 36 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-13
prerequisites:
  - "Servidor Linux con acceso SSH por clave y una consola alternativa (web, KVM o rescate)"
  - "[nftables + fail2ban](nftables_fail2ban.md) o nociones equivalentes de nftables"
  - "[Seguridad SSH](../linux/ssh_security.md)"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Port knocking y SPA — SSH invisible con knockd y fwknop

## El problema

Tu servidor tiene SSH abierto a Internet y los logs no paran: miles de intentos al día contra `root`, `admin` y `ubuntu`. Con claves y sin contraseña nadie va a entrar, pero el puerto sigue ahí, respondiendo a cualquiera. Cada fallo nuevo de OpenSSH es un problema tuyo desde el día en que se publica, y [fail2ban](nftables_fail2ban.md) solo actúa cuando el intento ya ha llegado.

La idea de esta página es la contraria: que el puerto de SSH no responda a nadie salvo a quien antes demuestre que tiene permiso. Para un escáner, el servidor está vacío. Tú, en cambio, llamas a la puerta de una forma acordada, el firewall te abre durante unos segundos solo a tu IP y entras.

Seguridad ante todo: si puedes, no expongas SSH. Siempre voy a recomendar meter la administración detrás de una VPN, y en particular de una VPN mesh como [NetBird](../networking/netbird.md): el servidor no escucha nada hacia Internet y entras por la red privada. Pero hay casos en los que algo tiene que quedar expuesto, por ejemplo un equipo desde el que no puedes instalar la VPN o la propia máquina que da acceso a ella. Para esos casos es esta página.

!!! note "Dónde se ha probado"
    Todo lo que hay aquí se ha probado el 13/12/2026 en un VPS con **Ubuntu 26.04.1** (OpenSSH 10.2p1, nftables 1.1.6, knockd 0.8, fwknop 2.6.11) y en otro con **Rocky Linux 10.3** (OpenSSH 9.9p1, firewalld 2.4.3, SELinux en `Enforcing`, knock y fwknop de EPEL), con un Mac como cliente. Las dos máquinas eran instancias de [SOAX](https://airetech.es/cloud/publica/computacion/), mi proveedor cloud de confianza. Las IPs de los ejemplos son de documentación (`203.0.113.10` el servidor, `198.51.100.7` tu casa).

Los pasos 1 a 4 son los de Ubuntu; lo que cambia en Rocky está en [su propia sección](#en-rocky-linux-10-y-otros-rhel). Nada de esto sustituye a lo básico de [Seguridad SSH](../linux/ssh_security.md): claves, sin contraseña y sin `root`. Es una capa más, no la única.

## 📋 Tabla de Contenidos

- [Las opciones, de menos a más](#las-opciones-de-menos-a-mas)
- [Antes de tocar nada: una red de seguridad](#antes-de-tocar-nada-una-red-de-seguridad)
- [Paso 1: SSH fuera del puerto 22](#paso-1-ssh-fuera-del-puerto-22)
- [Paso 2: un firewall que lo cierra todo](#paso-2-un-firewall-que-lo-cierra-todo)
- [Paso 3: port knocking clásico con knockd](#paso-3-port-knocking-clasico-con-knockd)
- [Paso 4: Single Packet Authorization con fwknop](#paso-4-single-packet-authorization-con-fwknop)
- [En Rocky Linux 10 (y otros RHEL)](#en-rocky-linux-10-y-otros-rhel)
- [Llamar sin pensar: ProxyCommand](#llamar-sin-pensar-proxycommand)
- [Clientes: Termius, SecureCRT, PuTTY y compañía](#clientes-termius-securecrt-putty-y-compania)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Para terminar](#para-terminar)
- [Referencias](#referencias)

## Las opciones, de menos a más

| Opción | Qué hace | Lo bueno | Lo malo |
|---|---|---|---|
| **Puerto no estándar** (p. ej. 65022) | SSH escucha en otro puerto | Desaparece casi todo el ruido de los bots | No es seguridad: un `nmap` completo lo encuentra |
| **fail2ban** | Banea IPs tras varios fallos | Reacciona a ataques reales | El puerto sigue abierto a todos |
| **Port knocking (knockd)** | Una secuencia de puertos abre el firewall a tu IP | Puerto cerrado para el resto | La secuencia viaja en claro: quien la vea la puede repetir |
| **Knocking solo con nftables** | La secuencia la siguen sets del propio firewall | Sin demonio | Mismo problema de repetición, y reglas difíciles de leer |
| **SPA (fwknop)** | Un único paquete cifrado y firmado abre el puerto | No se puede repetir ni falsificar | Hace falta un cliente específico |
| **VPN mesh** ([NetBird](../networking/netbird.md), [WireGuard](../linux/wireguard.md), [Tailscale](../networking/tailscale.md)) | SSH solo por la red privada | Lo más robusto: no queda nada expuesto | Otra pieza que mantener; si la VPN cae, te quedas fuera |

El tronco de esta página es la línea que recomiendo cuando SSH tiene que quedar expuesto: **puerto no estándar + firewall que lo cierra todo + SPA con fwknop**. knockd se monta antes porque es la forma más clara de entender la idea y, sobre todo, de ver por qué no basta. Si solo quieres el resultado, haz los pasos 1, 2 y 4.

## Antes de tocar nada: una red de seguridad

Todo lo que sigue cambia SSH o el firewall de una máquina a la que solo llegas por SSH. Un error y te quedas fuera. Antes de empezar:

1. **Comprueba que tienes consola alternativa** (la consola web del proveedor, KVM o modo rescate).
2. **Prueba siempre desde una conexión nueva**, nunca desde la sesión abierta: la regla `ct state established` mantiene viva tu sesión aunque hayas cerrado la puerta a todo lo demás. Es la trampa más habitual.
3. **Programa la vuelta atrás antes del cambio.** Guarda el estado bueno y deja a systemd el encargo de restaurarlo en 5 minutos:

```bash
# Antes del cambio: foto del estado bueno y temporizador de vuelta atrás
sudo nft list ruleset > /root/ruleset-bueno.nft
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  sh -c 'nft flush ruleset; nft -f /root/ruleset-bueno.nft'

# ...cambio arriesgado, y prueba desde OTRA terminal...

# Si entras: cancela
sudo systemctl stop vuelta-atras.timer
```

Lo ejecuta systemd, no tu sesión, así que se dispara aunque la conexión muera. En la prueba cargué unas reglas que olvidaban el puerto de SSH: las conexiones nuevas dejaron de entrar y el temporizador, programado a 90 s, restauró las reglas buenas a los 94. Ese desfase es la razón de `AccuracySec=1s`: sin él, systemd agrupa temporizadores con hasta un minuto de margen.

El temporizador no sobrevive a un reinicio. Para comprobar que todo arranca solo hace falta otra red: una unit persistente con `OnBootSec=` que abra SSH si nadie la desactiva a tiempo.

## Paso 1: SSH fuera del puerto 22

Cambiar de puerto no protege de un atacante decidido, pero limpia los logs del ruido automático y deja el 22 libre para que nada responda allí. En Ubuntu 24.04 y posteriores hay un detalle que confunde a mucha gente: **SSH arranca por socket de systemd** (`ssh.socket`), y quien escucha el puerto es systemd, no `sshd`. Si solo cambias `Port`, sigue escuchando en el 22.

La documentación del propio paquete (`/usr/share/doc/openssh-server/README.Debian.gz`) lo explica: un generador, `sshd-socket-generator`, lee la configuración de `sshd` y escribe los `ListenStream=` del socket. El cambio se hace en `sshd_config.d/` y luego se recarga systemd.

Primero, **los dos puertos a la vez**:

```bash
printf 'Port 22\nPort 65022\n' | sudo tee /etc/ssh/sshd_config.d/10-puerto.conf
sudo sshd -t                        # valida la sintaxis antes de aplicar
sudo systemctl daemon-reload        # vuelve a ejecutar el generador
sudo systemctl restart ssh.socket
sudo ss -tlnp | grep -E ':(22|65022) '
```

Desde otra terminal, `ssh -p 65022 ubuntu@203.0.113.10`. Solo cuando entras, quita el `Port 22` y repite `daemon-reload` y `restart ssh.socket`. El drop-in generado queda en `/run/systemd/generator/ssh.socket.d/addresses.conf` y es donde se ve qué puertos escucha de verdad.

## Paso 2: un firewall que lo cierra todo

Política `drop` en la entrada y solo lo imprescindible. En `/etc/nftables.conf`:

```nft
#!/usr/sbin/nft -f
flush ruleset

table inet filtro {
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif lo accept
    # ping, PMTU y descubrimiento de vecinos en IPv6
    meta l4proto { icmp, ipv6-icmp } accept
    # renovaciones DHCP: sin ellas el servidor pierde su IP
    udp dport 68 accept
    # SSH (se cerrará en el paso 3)
    tcp dport 65022 accept
  }
  chain forward {
    type filter hook forward priority filter; policy drop;
  }
}
```

Con la [vuelta atrás](#antes-de-tocar-nada-una-red-de-seguridad) armada, comprueba y carga las reglas, y prueba desde otra terminal:

```bash
sudo nft -c -f /etc/nftables.conf      # solo comprueba la sintaxis, no la lógica
sudo nft -f /etc/nftables.conf
sudo systemctl enable --now nftables.service
```

La línea del UDP 68 es fácil de olvidar. Las respuestas a una renovación DHCP normal suelen pasar como tráfico ya establecido, pero no conviene depender de ello: un VPS que pierde su IP no se arregla por SSH. No lo he visto fallar; es una precaución barata. Desde fuera, `nmap -Pn -p 22,80,443,65022 203.0.113.10` debe mostrar solo el 65022 abierto.

## Paso 3: port knocking clásico con knockd

knockd escucha el tráfico de la interfaz. Cuando una IP toca una secuencia de puertos cerrados en orden y a tiempo, ejecuta un comando: aquí, añadir esa IP a un set de nftables con caducidad.

```mermaid
sequenceDiagram
    participant C as Tu equipo
    participant F as nftables
    participant K as knockd
    C->>F: SYN 7113 (descartado)
    C->>F: SYN 51092 (descartado)
    C->>F: SYN 23307 (descartado)
    K-->>F: nft add element ... { tu IP timeout 30s }
    C->>F: SSH al 65022
    F->>C: aceptado (solo tu IP, 30 s)
```

```bash
sudo apt install knockd
```

En `/etc/nftables.conf`, un set con caducidad por elemento y SSH solo para quien esté dentro:

```nft
table inet filtro {
  set ssh_knock {
    type ipv4_addr
    flags timeout
  }
  chain input {
    # ...las reglas del paso 2, cambiando la de SSH por:
    ip saddr @ssh_knock tcp dport 65022 accept
  }
}
```

Y `/etc/knockd.conf`:

```ini
[options]
	UseSyslog
	Interface = ens3

[abrirSSH]
	sequence      = 7113,51092,23307
	seq_timeout   = 10
	tcpflags      = syn
	start_command = /usr/sbin/nft add element inet filtro ssh_knock { %IP% timeout 30s }
```

Tres decisiones que merecen explicación:

- **`Interface`**: el valor por defecto es `eth0`. En un VPS moderno la interfaz se llama distinto (aquí `ens3`, compruébalo con `ip -br a`) y, sin esta línea, knockd escucha donde no hay nada.
- **Sin `stop_command`**: la configuración de ejemplo que trae el paquete abre con `iptables -A` y necesita otra secuencia para cerrar. Con un set `timeout`, nftables borra la IP sola a los 30 s y no hay regla que se quede abierta si algo falla. Lo ya conectado sigue vivo gracias a `ct state established`.
- **La secuencia**: puertos altos y sin orden aparente. `7000,8000,9000`, la del ejemplo, la conoce todo el mundo.

Otra vez con la vuelta atrás armada antes de cargar:

```bash
sudo nft -f /etc/nftables.conf
sudo systemctl enable --now knockd
```

En Ubuntu, `/etc/default/knockd` trae `START_KNOCKD=0`, pero la unit de systemd no lo lee (solo usa `KNOCKD_OPTS`): basta con habilitarla. Desde el cliente:

```bash
knock -d 300 203.0.113.10 7113 51092 23307 && ssh -p 65022 ubuntu@203.0.113.10
```

El `-d 300` (300 ms entre golpes) no es opcional en la práctica. Sin pausa, una de cada tres llamadas desde mi Mac se quedó en el primer golpe: knockd registró `Stage 1` y nada más. Lo más probable es que los paquetes llegaran desordenados, porque knockd descarta la secuencia si llega un puerto fuera de orden. Con la pausa no falló ninguna.

### Por qué knockd no es suficiente

Con `tcpdump` en el servidor (o en cualquier punto intermedio, como la wifi de un hotel), la secuencia es esto:

```text
IP 198.51.100.7.50529 > 203.0.113.10.7113: Flags [S] ...
IP 198.51.100.7.50531 > 203.0.113.10.51092: Flags [S] ...
IP 198.51.100.7.50533 > 203.0.113.10.23307: Flags [S] ...
```

Tres puertos, en claro. Quien lo vea puede repetirlos desde su IP y el puerto se le abre igual que a ti. knockd tiene `One_Time_Sequences` (cada secuencia vale una vez y se tacha de un fichero), pero entonces tienes que llevar la lista sincronizada en el cliente. Para eso existe SPA.

## Paso 4: Single Packet Authorization con fwknop

Con SPA, el cliente envía un solo paquete UDP cifrado (Rijndael) y autenticado (HMAC-SHA256), que lleva dentro la IP a autorizar, el puerto que pides y un valor aleatorio. El servidor nunca responde, así que desde fuera no hay nada que escanear. Y si alguien captura el paquete y lo reenvía, fwknopd lo rechaza: guarda un resumen de cada paquete válido y detecta la repetición.

```mermaid
sequenceDiagram
    participant C as Tu equipo
    participant D as fwknopd (UDP 62201)
    participant F as nftables
    C->>D: paquete SPA cifrado + HMAC (sin respuesta)
    D->>D: verifica HMAC, descifra, comprueba que no es repetido
    D-->>F: nft add element ... { tu IP timeout 30s }
    C->>F: SSH al 65022
    F->>C: aceptado (solo tu IP, 30 s)
```

### Dos sorpresas en Ubuntu

1. **fwknopd no sabe hablar con nftables.** `fwknopd -V` dice que está compilado para `/usr/sbin/iptables`. La salida es `CMD_CYCLE_OPEN`: un comando propio que fwknopd ejecuta al recibir un paquete válido, con la IP en `$IP`.
2. **Debian quitó la captura con libpcap** en la versión 2.6.10-19 (lo explica `/usr/share/doc/fwknop-server/NEWS.Debian.gz`) y la sustituyó por NFQ, que se configura con tabla y cadena de iptables. Con un firewall solo de nftables, lo más limpio es el **servidor UDP** de fwknopd: un socket normal que recibe el paquete y nunca contesta. Si arrancas sin configurar nada, el propio fwknopd avisa: `pcap capture not compiled in, forcing UDP server mode`.

### Claves, en el cliente

Las claves van primero, antes de tocar el firewall: el servidor las necesita para reconocerte. En macOS, `brew install fwknop`; en Debian y Ubuntu, `apt install fwknop-client`. Un solo comando las genera y guarda una configuración con nombre en `~/.fwknoprc`:

```bash
fwknop -A tcp/65022 -a 198.51.100.7 -D 203.0.113.10 -p 62201 -P udp \
  --key-gen --use-hmac -n miservidor --save-rc-stanza
```

### Servidor

```bash
sudo apt install fwknop-server
```

En `/etc/fwknop/fwknopd.conf`, cambia la línea `ENABLE_NFQ_CAPTURE Y;` por:

```text
ENABLE_UDP_SERVER           Y;
UDPSERV_PORT                62201;
```

`/etc/fwknop/access.conf`, con permisos `600`. Copia `KEY_BASE64` y `HMAC_KEY_BASE64` de tu `~/.fwknoprc` y pégalas desde la sesión SSH que ya tienes abierta:

```text
SOURCE                  ANY
REQUIRE_SOURCE_ADDRESS  Y
OPEN_PORTS              tcp/65022
KEY_BASE64              <clave de cifrado>
HMAC_KEY_BASE64         <clave HMAC>
CMD_CYCLE_OPEN          /usr/sbin/nft add element inet filtro ssh_spa { $IP timeout 30s }
CMD_CYCLE_CLOSE         NONE
CMD_CYCLE_TIMER         30
```

`CMD_CYCLE_CLOSE NONE` es intencionado, igual que en knockd: el cierre lo hace la caducidad del set. `REQUIRE_SOURCE_ADDRESS Y` obliga al cliente a meter una IP concreta dentro del paquete, en vez de «la que te llegue».

```bash
# el paquete trae START_DAEMON="no"
sudo sed -i 's/^START_DAEMON=.*/START_DAEMON="yes"/' /etc/default/fwknop-server
sudo systemctl enable --now fwknop-server
sudo ss -ulnp | grep 62201
```

### Cerrar la puerta

Ahora sí, el firewall. Este es el `/etc/nftables.conf` final completo, el que se queda en el servidor: el del paso 2 con el set `ssh_spa` y el puerto UDP de fwknopd. Si te saltaste el paso 3, no necesitas nada de él.

```nft
#!/usr/sbin/nft -f
flush ruleset

table inet filtro {
  set ssh_spa {
    type ipv4_addr
    flags timeout
  }
  chain input {
    type filter hook input priority filter; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif lo accept
    # ping, PMTU y descubrimiento de vecinos en IPv6
    meta l4proto { icmp, ipv6-icmp } accept
    # renovaciones DHCP: sin ellas el servidor pierde su IP
    udp dport 68 accept
    # fwknopd: recibe el SPA y nunca contesta
    udp dport 62201 accept
    # SSH solo tras un SPA válido
    ip saddr @ssh_spa tcp dport 65022 accept
  }
  chain forward {
    type filter hook forward priority filter; policy drop;
  }
}
```

Arma la vuelta atrás y carga las reglas:

```bash
sudo nft list ruleset > /root/ruleset-bueno.nft
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  sh -c 'nft flush ruleset; nft -f /root/ruleset-bueno.nft'
sudo nft -f /etc/nftables.conf
```

Y desde **otra** terminal:

```bash
fwknop -n miservidor && ssh -p 65022 ubuntu@203.0.113.10
```

Si entras, cancela la vuelta atrás con `sudo systemctl stop vuelta-atras.timer` y, si venías del paso 3, retira knockd con `sudo systemctl disable --now knockd`. En el servidor, `journalctl -u fwknop-server` muestra el paquete aceptado y el comando ejecutado:

```text
(stanza #1) SPA Packet from IP: 198.51.100.7 received with access source match
[198.51.100.7] (stanza #1) Running CMD_CYCLE_OPEN command: /usr/sbin/nft add element inet filtro ssh_spa { 198.51.100.7 timeout 30s }
```

`-a` fija la IP que se autoriza. Si tu IP de casa cambia, `-R` hace que el cliente la averigüe preguntando a un servicio web externo (configurable con `--resolve-url`); tenlo en cuenta si no quieres depender de terceros.

### La prueba que importa: repetir el paquete

Capturé un paquete SPA válido en el servidor (247 bytes de base64, ilegibles sin las claves), esperé a que caducara la autorización y lo reenvié idéntico desde el Mac con `nc -u`. El puerto siguió cerrado y fwknopd lo registró así:

```text
Replay detected from source IP: 198.51.100.7, Destination proto/port: 17/62201, ...
```

Es la prueba que justifica todo el montaje, y justo lo que knockd no puede hacer. Tras un reinicio, nftables y fwknop-server arrancan solos y el SPA sigue funcionando: lo comprobé reiniciando el servidor con una unit de rescate por si acaso.

## En Rocky Linux 10 (y otros RHEL)

La idea es la misma, pero en Rocky Linux 10.3 cambian casi todas las piezas. Lo probé en una instancia recién creada, con la imagen cloud oficial. Lo que sigue debería valer igual para RHEL 10 y AlmaLinux 10, que comparten paquetes, SELinux y firewalld, pero solo lo he comprobado en Rocky.

| | Ubuntu 26.04 | Rocky Linux 10.3 |
|---|---|---|
| Cómo arranca SSH | `ssh.socket` (systemd escucha el puerto) | `sshd.service` (escucha `sshd`) |
| Cambiar el puerto | `daemon-reload` + `restart ssh.socket` | **SELinux**: `semanage port` + `restart sshd` |
| Firewall de la imagen | nftables instalado, sin reglas | Ninguno (ni firewalld ni nftables) |
| Lo natural | nftables a mano | firewalld (nftables por debajo) |
| knockd / fwknop | Repositorios de Ubuntu | **EPEL**: `knock-server`, `fwknop` |
| Captura de fwknopd | Sin libpcap: servidor UDP | Con libpcap: **no hace falta abrir el UDP** |
| Abre el firewall con | iptables (inservible aquí) | `firewall-cmd --direct` (tampoco sirve, ver abajo) |
| Extra a vigilar | — | Cockpit escuchando en el 9090 |

### SSH en el 65022: SELinux primero

Con SELinux en `Enforcing`, `sshd` solo puede escuchar en los puertos de tipo `ssh_port_t`, que de serie es solo el 22. Lo comprobé a propósito, añadiendo `Port 65022` sin más:

- `sshd -t` dijo que la configuración era correcta.
- `systemctl restart sshd` terminó bien y el servicio quedó `active`.
- Pero el 65022 no escuchaba. Solo el journal lo contaba: `error: Bind to port 65022 on 0.0.0.0 failed: Permission denied.`

Es una trampa silenciosa: si en ese momento quitas el 22, te quedas fuera. El arreglo es etiquetar el puerto antes:

```bash
sudo semanage port -a -t ssh_port_t -p tcp 65022
sudo semanage port -l | grep ^ssh_port_t      # ssh_port_t  tcp  65022, 22
sudo systemctl restart sshd
```

`semanage` viene en `policycoreutils-python-utils`, ya instalado en la imagen. Una diferencia menor: el `sudo` de RHEL no busca en `/usr/local/sbin` (su `secure_path` no lo incluye), así que tus propios scripts se llaman con la ruta completa.

### firewalld en vez de nftables a mano

La imagen no trae firewall. Con `dnf install firewalld` se instala con el backend `nftables`, y su zona `public` permite de serie `ssh`, `dhcpv6-client` y `cockpit`. Cockpit, la consola web de administración, ya estaba escuchando en el 9090 sin firewall delante: revísalo en cualquier imagen RHEL.

La red de seguridad es la misma que en Ubuntu, con un añadido: la foto incluye `/etc/firewalld`, y la vuelta atrás, además de cargar las reglas guardadas, restaura ese directorio y reinicia firewalld (o lo para, si antes no estaba activo). Así la probé.

El equivalente al set con caducidad es un **ipset de firewalld con `timeout`**, y la regla que abre SSH es una regla avanzada (*rich rule*) que solo acepta a las IPs del ipset:

```bash
F="sudo firewall-cmd --permanent"
$F --new-ipset=ssh_spa --type=hash:ip --option=timeout=30
$F --zone=public --add-rich-rule='rule family=ipv4 source ipset=ssh_spa port port=65022 protocol=tcp accept'
$F --zone=public --remove-service=ssh --remove-service=cockpit
$F --zone=public --set-target=DROP
sudo firewall-cmd --reload
```

`--set-target=DROP` importa para la invisibilidad: con el destino por defecto, firewalld rechaza y un `nmap` ve los puertos como `closed`, es decir, ve que ahí hay una máquina. Con `DROP` los ve `filtered`, como en Ubuntu.

Cada entrada que se añade al ipset hereda los 30 s y desaparece sola:

```bash
sudo firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7
sudo nft list set inet firewalld ssh_spa      # ... 198.51.100.7 expires 27s...
```

### knockd con firewalld

```bash
sudo dnf install epel-release
sudo dnf install knock-server
```

El ejemplo de `/etc/knockd.conf` en Rocky es distinto al de Ubuntu (mezcla puertos UDP y TCP), pero también abre con `iptables`, que aquí no sirve. Con el ipset (`ssh_knock`, creado igual que `ssh_spa`) basta con cambiar el comando:

```ini
[options]
	UseSyslog
	Interface = ens3

[abrirSSH]
	sequence      = 7113,51092,23307
	seq_timeout   = 10
	tcpflags      = syn
	start_command = /usr/bin/firewall-cmd --ipset=ssh_knock --add-entry=%IP%
```

Una cosa que me pasó con los dos paquetes de EPEL: justo después de instalarlos, `systemctl enable --now` los dejó parados, y `systemctl status` avisaba de que la unit había cambiado en disco. Un `sudo systemctl daemon-reload` antes de arrancarlos lo resolvió. SELinux no puso pegas: knockd y fwknopd tienen contexto `bin_t` y pudieron llamar a `firewall-cmd` sin denegaciones.

### fwknop con firewalld: el modo nativo no sirve

```bash
# servidor y cliente en el mismo paquete; el servicio es fwknopd
sudo dnf install fwknop
```

Aquí hay dos buenas noticias y una mala:

- **Buena**: el fwknop de EPEL captura con libpcap (`PCAP_INTF ens3;` en `fwknopd.conf`; el valor por defecto es `eth0`). Lee el paquete SPA en la interfaz antes de que el firewall lo descarte, así que el puerto UDP 62201 puede seguir cerrado: no hay nada abierto que escanear.
- **Buena**: viene compilado para firewalld (`fwknopd -V` dice `compiled for firewall bin: /usr/bin/firewall-cmd`).
- **Mala**: ese modo nativo no funciona en Rocky 10.

Lo intenté tal cual:

1. **No arranca.** Al iniciar, fwknopd comprueba si puede usar comentarios en sus reglas con `firewall-cmd --direct --passthrough`; la prueba falla (`Warning: Could not use the 'comment' match`) y el proceso termina.
2. **Arranca, pero no entras.** Con `ENABLE_FIREWD_COMMENT_CHECK N;` arranca y, al recibir un SPA válido, registra `Added access rule to FWKNOP_INPUT`, pero la conexión no pasa.
3. **Por qué.** Las reglas `--direct` van a una tabla aparte de iptables-nft (`table ip filter`), y en nftables un paquete aceptado en una tabla puede seguir siendo descartado en otra. La zona de firewalld en `DROP` lo tira igual.

La solución es la misma que en Ubuntu, `CMD_CYCLE_OPEN`, pero llamando a `firewall-cmd`. En `/etc/fwknop/access.conf`:

```text
SOURCE                  ANY
REQUIRE_SOURCE_ADDRESS  Y
OPEN_PORTS              tcp/65022
KEY_BASE64              <clave de cifrado>
HMAC_KEY_BASE64         <clave HMAC>
CMD_CYCLE_OPEN          /usr/bin/firewall-cmd --ipset=ssh_spa --add-entry=$IP
CMD_CYCLE_CLOSE         NONE
CMD_CYCLE_TIMER         30
```

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now fwknopd
```

Desde el cliente, nada cambia: `fwknop -n miservidor && ssh -p 65022 rocky@203.0.113.10`. El journal muestra `Running CMD_CYCLE_OPEN command: /usr/bin/firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7`. La prueba de reenviar un paquete capturado da el mismo `Replay detected` que en Ubuntu. Y tras reiniciar el servidor, firewalld y fwknopd arrancan solos con SELinux en `Enforcing` y el SPA sigue abriendo la puerta.

Un detalle que queda: aunque no se use, fwknopd crea al arrancar su cadena `FWKNOP_INPUT` en una `table ip filter` de iptables-nft. Su política es aceptar, así que no abre ni cierra nada, pero aparece en `nft list tables` y conviene saber de dónde sale.

## Llamar sin pensar: ProxyCommand

Escribir `fwknop` antes de cada `ssh` cansa. OpenSSH puede hacerlo por ti: `ProxyCommand` ejecuta un comando en lugar de abrir la conexión, y ese comando puede llamar primero y después conectar. En `~/.ssh/config`:

```text
Host miservidor
    HostName 203.0.113.10
    User ubuntu
    Port 65022
    ProxyCommand sh -c 'fwknop -n %n >/dev/null 2>&1; sleep 1; exec nc %h %p'
```

`%n` es el nombre que escribes (`miservidor`), que coincide con la configuración guardada en `~/.fwknoprc`; `%h` y `%p`, el host y el puerto reales. Con esto, `ssh miservidor`, `scp` y `rsync` funcionan como siempre. La misma idea vale para knockd cambiando `fwknop -n %n` por `knock -d 300 %h 7113 51092 23307`.

## Clientes: Termius, SecureCRT, PuTTY y compañía

Ningún cliente SSH popular habla SPA de serie. Lo que cambia es si puede ejecutar algo antes de conectar, que es lo que necesitas para llamar:

| Cliente | Knocking propio | Antes de conectar | Con fwknop |
|---|---|---|---|
| **OpenSSH** (Linux, macOS, Windows) | No | `ProxyCommand` | Sí, con la receta de arriba |
| **SecureCRT** | No como tal | Opción «execute local shell command» (según VanDyke, sirve para port knocking) | Sí, llamando a `fwknop` |
| **PuTTY** | No | Desde la 0.84, «Command to run before connection» o `-preconnectcommand` | Sí, llamando a `fwknop` |
| **KiTTY** (fork de PuTTY) | Sí, secuencia de puertos en la pestaña Connection | — | No |
| **MobaXterm** | No | No consta; en 2016 sus desarrolladores recomendaban lanzar un cliente de knock aparte | A mano, antes de conectar |
| **Termius** | Lo tuvo y lo quitó (iOS 4.11.10, Android 5.8.0, 2022) | Snippets, según Termius | No desde la app |

Para el móvil, el cliente SPA es **Fwknop2** en Android, con importación de claves por QR. Para Windows con interfaz gráfica existe **fwknop-gui**. No los he probado; compruébalo en tu tienda de aplicaciones antes de depender de ellos para entrar.

## Troubleshooting

| Síntoma | Causa | Comprobación |
|---|---|---|
| Tras cambiar `Port`, sigue escuchando en el 22 | SSH va por `ssh.socket` y no se recargó el generador | `daemon-reload` y `restart ssh.socket`; mira `/run/systemd/generator/ssh.socket.d/` |
| «Funciona» pero desde fuera no entras | Probaste desde la sesión abierta (`ct state established`) | Prueba siempre desde una terminal nueva |
| knockd solo registra `Stage 1` | Golpes demasiado seguidos, llegan desordenados | `knock -d 300` |
| knockd no registra nada | Escucha en `eth0`, que no existe | `Interface =` con el nombre de `ip -br a` |
| El servidor se queda sin red al cabo de horas | El firewall bloquea las renovaciones DHCP | `udp dport 68 accept` |
| fwknopd no recibe nada | Sigue en modo NFQ, o falta abrir el UDP | `ENABLE_UDP_SERVER Y;` y `ss -ulnp \| grep 62201` |
| `Replay detected` con tu propio cliente | Reenviaste un paquete ya usado | Genera uno nuevo: `fwknop -n miservidor` |
| SPA aceptado pero no entras | Te ve con otra IP (NAT, VPN, IPv6) | Compara la IP del log de fwknopd con la tuya; `-a` o `-R` |
| Rocky: `sshd` activo pero el puerto nuevo no escucha | SELinux no permite ese puerto a `sshd` | `journalctl -u sshd` (`Bind to port ... Permission denied`); `semanage port -a -t ssh_port_t -p tcp 65022` |
| Rocky: knockd o fwknopd no arrancan tras instalarlos | systemd no ha recargado las units nuevas | `systemctl daemon-reload` y volver a arrancar |
| Rocky: fwknopd acepta el SPA pero no entras | Modo nativo `--direct`: la zona de firewalld lo descarta igual | `CMD_CYCLE_OPEN` con un ipset de firewalld |
| Rocky: `nmap` ve los puertos `closed` | Zona con el destino por defecto (rechaza) | `firewall-cmd --permanent --zone=public --set-target=DROP` |

## Buenas prácticas

- **La vuelta atrás, antes del cambio.** Un temporizador de 5 minutos cuesta una línea y evita un viaje a la consola del proveedor.
- **SPA mejor que knocking.** knockd sirve para aprender; para dejarlo en producción, fwknop.
- **El cierre, en el firewall.** Sets con `timeout` en vez de comandos de cierre: si el demonio muere, nada queda abierto.
- **SSH sigue bien configurado.** Claves, sin contraseña, sin `root`: si alguien consigue llamar, sigue sin poder entrar.
- **Ten un plan B para entrar.** Consola del proveedor o una VPN como [WireGuard](../linux/wireguard.md). Si pierdes las claves de fwknop, el SPA también te deja fuera a ti.
- **IPv6, a propósito.** Los sets de esta página son de IPv4. Si tu servidor y tu red tienen IPv6, añade un set `ipv6_addr` y `start_command_6` (knockd) o una regla equivalente; si no, asegúrate de que el puerto tampoco está abierto por IPv6.

## Para terminar

Lo primero sigue siendo no exponer nada: para administrar servidores, una VPN mesh como [NetBird](../networking/netbird.md). Si estás eligiendo, tienes la [comparativa entre Tailscale, NetBird y ZeroTier](../networking/vpn_overlay_comparison.md) y cómo [pasar de una VPN tradicional a una mesh](../networking/vpn_to_mesh_migration.md).

Cuando algo tiene que quedar expuesto por algún motivo, mi receta es la de esta página: SSH en un puerto no estándar, un firewall que lo descarta todo y fwknop delante. knockd está bien para entender la idea en una tarde, pero después de ver su secuencia pasar en claro por `tcpdump` no lo dejaría en producción.

## Referencias

- [fwknop: documentación y tutorial de SPA](https://www.cipherdyne.org/fwknop/docs/fwknop-tutorial.html) · [repositorio](https://github.com/mrash/fwknop)
- `man knockd`, `man fwknopd`, `man ssh_config` (ProxyCommand), `man systemd-run`
- `man firewall-cmd` (ipsets y `--set-target`), `man firewalld.ipset`, `man semanage-port`
- [OpenSSH en Debian: activación por socket](https://salsa.debian.org/ssh-team/openssh/-/blob/master/debian/openssh-server.README.Debian) (`README.Debian`)
- [Wiki de nftables: sets](https://wiki.nftables.org/wiki-nftables/index.php/Sets) · [ejemplo de port knocking con nftables](https://wiki.nftables.org/wiki-nftables/index.php/Port_knocking_example)
- [PuTTY: comando antes de conectar](https://www.chiark.greenend.org.uk/~sgtatham/putty/wishlist/connection-hook.html) · [SecureCRT: funciones](https://www.vandyke.com/products/securecrt/features.html) · [Termius: cambios en iOS](https://docs.termius.com/changelog/ios)
- [nftables + fail2ban](nftables_fail2ban.md) · [Seguridad SSH](../linux/ssh_security.md) · [Firewall de red](firewall_red.md) · [Zero Trust](zero_trust.md)
