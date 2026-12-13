---
title: "Port knocking y SPA en Rocky Linux 10 y RHEL: firewalld y SELinux"
description: "SSH invisible en Rocky Linux 10, RHEL 10 o AlmaLinux 10: puerto nuevo con SELinux, firewalld con ipsets que caducan, knockd y fwknop de EPEL, y por qué el modo nativo de fwknop para firewalld no abre nada. Probado en Rocky Linux 10.3."
keywords: "port knocking, fwknop, spa, knockd, rocky linux, rhel, almalinux, firewalld, ipset, rich rule, selinux, semanage, epel, ssh, hardening"
tags: ['cybersecurity', 'firewall', 'hardening']
updated: 2026-12-13
difficulty: intermediate
estimated_time: 24 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-13
prerequisites:
  - "Servidor Rocky Linux 10, RHEL 10 o AlmaLinux 10 con acceso SSH por clave y una consola alternativa (web, KVM o rescate)"
  - "[Vuelta atrás automática](../linux/vuelta_atras_automatica.md)"
  - "[Seguridad SSH](../linux/ssh_security.md)"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Port knocking y SPA en Rocky Linux 10 y RHEL: firewalld y SELinux

## El problema

Tienes un servidor con Rocky Linux, RHEL o AlmaLinux y quieres que su SSH no responda a nadie salvo a quien antes llame a la puerta. Quizá ya has leído [cómo lo monté en Ubuntu](port_knocking.md) y has visto que allí todo es nftables a mano y `ssh.socket`. En RHEL la idea es la misma, pero cambian casi todas las piezas: SELinux decide en qué puertos puede escuchar `sshd`, el firewall natural es firewalld, knockd y fwknop vienen de EPEL y el modo de fwknop pensado para firewalld no abre nada.

Esta página va de principio a fin en Rocky Linux 10: SSH en el 65022, un firewalld que lo descarta todo, port knocking con knockd y Single Packet Authorization (SPA) con fwknop. Por qué SPA y no solo knocking, y qué alternativas hay (la primera, no exponer SSH y entrar por una VPN), lo cuento en la [página de Ubuntu](port_knocking.md#las-opciones-de-menos-a-mas).

!!! note "Dónde se ha probado"
    Todo lo que hay aquí se ha probado el 13/12/2026 en una instancia recién creada con la imagen cloud oficial de **Rocky Linux 10.3**: OpenSSH 9.9p1, firewalld 2.4.3, nftables 1.1.5, knock-server 0.8-11.el10_1 y fwknop 2.6.11-4.el10_1 (los dos de EPEL), selinux-policy 42.1.27 y SELinux en `Enforcing`, con un Mac como cliente. La máquina era una instancia de [SOAX](https://airetech.es/cloud/publica/computacion/), mi proveedor cloud de confianza. Debería valer igual para RHEL 10 y AlmaLinux 10, que comparten paquetes, SELinux y firewalld, pero solo lo he comprobado en Rocky. Las IPs son de documentación (`203.0.113.10` el servidor, `198.51.100.7` tu casa).

## 📋 Tabla de Contenidos

- [Qué cambia respecto a Ubuntu](#que-cambia-respecto-a-ubuntu)
- [Antes de tocar nada: la vuelta atrás](#antes-de-tocar-nada-la-vuelta-atras)
- [Paso 1: SSH en el 65022, SELinux primero](#paso-1-ssh-en-el-65022-selinux-primero)
- [Paso 2: firewalld que lo descarta todo](#paso-2-firewalld-que-lo-descarta-todo)
- [Paso 3: knockd con firewalld](#paso-3-knockd-con-firewalld)
- [Paso 4: fwknop con firewalld](#paso-4-fwknop-con-firewalld)
- [Reinicio y un detalle que queda](#reinicio-y-un-detalle-que-queda)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Qué cambia respecto a Ubuntu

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

Si solo quieres el resultado, haz los pasos 1, 2 y 4. knockd (paso 3) sirve para entender la idea, pero su secuencia viaja en claro y quien la vea la puede repetir.

## Antes de tocar nada: la vuelta atrás

Todo lo que sigue cambia SSH o el firewall de una máquina a la que solo llegas por SSH. Un error y te quedas fuera. Antes de empezar:

1. **Comprueba que tienes consola alternativa** (la consola web del proveedor, KVM o modo rescate).
2. **Prueba siempre desde una conexión nueva**, nunca desde la sesión abierta: firewalld acepta el tráfico de las conexiones ya establecidas, así que tu sesión sigue viva aunque hayas cerrado la puerta a todo lo demás. Es la trampa más habitual.
3. **Arma la vuelta atrás antes de cada cambio**: un temporizador de systemd que, si no lo cancelas en 5 minutos, devuelve la máquina al último estado bueno.

En Rocky no basta con guardar las reglas de nftables: firewalld guarda su configuración en `/etc/firewalld` y la vuelve a cargar al reiniciarse, y con SELinux los ficheros restaurados tienen que conservar su contexto. Por eso uso dos scripts. `guardar-estado` hace la foto del estado bueno: `/etc/ssh/sshd_config.d`, `/etc/firewalld`, las reglas que hay cargadas y qué servicios estaban activos. `restaurar-estado` la devuelve: carga las reglas a mano, restaura los ficheros, les aplica `restorecon`, reinicia `sshd` y deja cada servicio como estaba. Los dos, línea a línea, los explico a fondo en [Vuelta atrás automática](../linux/vuelta_atras_automatica.md#rocky-linux-con-firewalld). Usan `nft`: si `command -v nft` no devuelve nada, instálalo antes con `sudo dnf install nftables`.

```bash
# Antes de cada cambio: foto del estado bueno y temporizador de vuelta atrás
sudo /usr/local/sbin/guardar-estado
sudo systemd-run --unit=vuelta-atras --on-active=5min --timer-property=AccuracySec=1s \
  /usr/local/sbin/restaurar-estado

# ...cambio arriesgado, y prueba desde OTRA terminal...

# Si entras: cancela y guarda el estado nuevo como bueno
sudo systemctl stop vuelta-atras.timer
sudo /usr/local/sbin/guardar-estado
```

Los scripts van con la ruta completa a propósito: el `sudo` de RHEL no busca en `/usr/local/sbin`, porque su `secure_path` no lo incluye.

## Paso 1: SSH en el 65022, SELinux primero

Con SELinux en `Enforcing`, `sshd` solo puede escuchar en los puertos de tipo `ssh_port_t`, que de serie es solo el 22. Lo comprobé a propósito, añadiendo `Port 65022` sin más:

- `sshd -t` dijo que la configuración era correcta.
- `systemctl restart sshd` terminó bien y el servicio quedó `active`.
- Pero el 65022 no escuchaba. Solo el journal lo contaba: `error: Bind to port 65022 on 0.0.0.0 failed: Permission denied.`

Es una trampa silenciosa: si en ese momento quitas el 22, te quedas fuera. El orden seguro es etiquetar el puerto, escuchar en los dos a la vez y quitar el 22 solo cuando hayas entrado por el nuevo. Con la vuelta atrás armada:

```bash
sudo semanage port -a -t ssh_port_t -p tcp 65022
sudo semanage port -l | grep ^ssh_port_t      # ssh_port_t  tcp  65022, 22
printf 'Port 22\nPort 65022\n' | sudo tee /etc/ssh/sshd_config.d/10-puerto.conf
sudo sshd -t                        # valida la sintaxis antes de aplicar
sudo systemctl restart sshd
sudo ss -tlnp | grep -E ':(22|65022) '
```

`semanage` viene en `policycoreutils-python-utils`, ya instalado en la imagen. Desde otra terminal, `ssh -p 65022 rocky@203.0.113.10`. Solo cuando entras, deja el fichero con el puerto nuevo y nada más:

```bash
printf 'Port 65022\n' | sudo tee /etc/ssh/sshd_config.d/10-puerto.conf
sudo sshd -t && sudo systemctl restart sshd
```

Prueba otra vez desde una terminal nueva, cancela la vuelta atrás y guarda la foto. Como la imagen no trae firewall, en este punto el 65022 está abierto a todo Internet: el paso 2 lo cierra.

## Paso 2: firewalld que lo descarta todo

```bash
sudo dnf install firewalld
sudo systemctl enable --now firewalld
```

firewalld se instala con el backend `nftables`, y su zona `public` permite de serie `ssh` (el 22), `dhcpv6-client` y `cockpit`. Arráncalo con la vuelta atrás armada: tu sesión sigue viva por ser una conexión establecida, pero el 65022 no está entre lo permitido y no admite conexiones nuevas hasta que termines este paso. Cockpit, la consola web de administración, ya estaba escuchando en el 9090 sin firewall delante: revísalo en cualquier imagen RHEL.

El equivalente al set con caducidad de nftables es un **ipset de firewalld con `timeout`**, y la regla que abre SSH es una regla avanzada (*rich rule*) que solo acepta a las IPs del ipset:

```bash
F="sudo firewall-cmd --permanent"
$F --new-ipset=ssh_spa --type=hash:ip --option=timeout=30
$F --zone=public --add-rich-rule='rule family=ipv4 source ipset=ssh_spa port port=65022 protocol=tcp accept'
$F --zone=public --remove-service=ssh --remove-service=cockpit
$F --zone=public --set-target=DROP
sudo firewall-cmd --reload
```

`--set-target=DROP` importa para la invisibilidad: con el destino por defecto, firewalld rechaza y un `nmap` ve los puertos como `closed`, es decir, ve que ahí hay una máquina. Con `DROP` los ve `filtered`, como en Ubuntu.

Para probar antes de tener SPA, mete tu IP a mano en el ipset desde la sesión abierta. Cada entrada hereda los 30 s y desaparece sola:

```bash
sudo firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7
sudo nft list set inet firewalld ssh_spa      # ... 198.51.100.7 expires 27s...
```

En esos 30 s, desde otra terminal, `ssh -p 65022 rocky@203.0.113.10`. Si entras, cancela la vuelta atrás y guarda la foto. La zona queda así en `/etc/firewalld/zones/public.xml` (quito la línea de descripción), sin más servicio que `dhcpv6-client`:

```xml
<zone target="DROP">
  <short>Public</short>
  <service name="dhcpv6-client"/>
  <rule family="ipv4">
    <source ipset="ssh_spa"/>
    <port port="65022" protocol="tcp"/>
    <accept/>
  </rule>
  <forward/>
</zone>
```

## Paso 3: knockd con firewalld

```bash
sudo dnf install epel-release
sudo dnf install knock-server
```

El ejemplo de `/etc/knockd.conf` en Rocky es distinto al de Ubuntu (mezcla puertos UDP y TCP), pero también abre con `iptables`, que aquí no sirve. Lo que hace falta es otro ipset, `ssh_knock`, creado igual que `ssh_spa` y con su regla:

```bash
F="sudo firewall-cmd --permanent"
$F --new-ipset=ssh_knock --type=hash:ip --option=timeout=30
$F --zone=public --add-rich-rule='rule family=ipv4 source ipset=ssh_knock port port=65022 protocol=tcp accept'
sudo firewall-cmd --reload
```

Y `/etc/knockd.conf`, que mete en ese ipset la IP que llama bien:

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

`Interface` vale `eth0` por defecto y en un VPS moderno la interfaz se llama distinto (aquí `ens3`, compruébalo con `ip -br a`). No hay `stop_command`: el ipset borra la IP solo a los 30 s y no queda nada abierto si algo falla.

Una cosa que me pasó con los dos paquetes de EPEL: justo después de instalarlos, `systemctl enable --now` los dejó parados, y `systemctl status` avisaba de que la unit había cambiado en disco. Un `daemon-reload` antes de arrancarlos lo resolvió:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now knockd
```

Desde el cliente, con 300 ms entre golpes (sin pausa, en Ubuntu una de cada tres llamadas se quedaba en el primero; lo explico en la [página de Ubuntu](port_knocking.md#paso-3-port-knocking-clasico-con-knockd)):

```bash
knock -d 300 203.0.113.10 7113 51092 23307 && ssh -p 65022 rocky@203.0.113.10
```

El journal de knockd muestra `abrirSSH: running command: /usr/bin/firewall-cmd --ipset=ssh_knock --add-entry=198.51.100.7`. SELinux no puso pegas: knockd y fwknopd tienen contexto `bin_t` y pudieron llamar a `firewall-cmd` sin denegaciones.

## Paso 4: fwknop con firewalld

### Claves, en el cliente

Las claves van primero: el servidor las necesita para reconocerte. En macOS, `brew install fwknop`; en Debian y Ubuntu, `apt install fwknop-client`. Un solo comando las genera y guarda una configuración con nombre en `~/.fwknoprc`:

```bash
fwknop -A tcp/65022 -a 198.51.100.7 -D 203.0.113.10 -p 62201 -P udp \
  --key-gen --use-hmac -n miservidor --save-rc-stanza
```

### Servidor: el modo nativo no sirve

```bash
# servidor y cliente en el mismo paquete; el servicio es fwknopd
sudo dnf install fwknop
```

Aquí hay dos buenas noticias y una mala:

- **Buena**: el fwknop de EPEL captura con libpcap. Lee el paquete SPA en la interfaz antes de que el firewall lo descarte, así que el puerto UDP 62201 puede seguir cerrado: no hay nada abierto que escanear.
- **Buena**: viene compilado para firewalld (`fwknopd -V` dice `compiled for firewall bin: /usr/bin/firewall-cmd`).
- **Mala**: ese modo nativo no funciona en Rocky 10.

Lo intenté tal cual:

1. **No arranca.** Al iniciar, fwknopd comprueba si puede usar comentarios en sus reglas con `firewall-cmd --direct --passthrough`; la prueba falla (`Warning: Could not use the 'comment' match`) y el proceso termina.
2. **Arranca, pero no entras.** Con `ENABLE_FIREWD_COMMENT_CHECK N;` arranca y, al recibir un SPA válido, registra `Added access rule to FWKNOP_INPUT`, pero la conexión no pasa.
3. **Por qué.** Las reglas `--direct` van a una tabla aparte de iptables-nft (`table ip filter`), y en nftables un paquete aceptado en una tabla puede seguir siendo descartado en otra. La zona de firewalld en `DROP` lo tira igual.

La solución es `CMD_CYCLE_OPEN`: un comando propio que fwknopd ejecuta al recibir un paquete válido, con la IP en `$IP`. Aquí, meterla en el ipset `ssh_spa` del paso 2.

### Configuración probada

En `/etc/fwknop/fwknopd.conf`, la interfaz (el valor por defecto es `eth0`) y la comprobación de comentarios desactivada, que sigue haciendo falta para que arranque:

```text
PCAP_INTF                   ens3;
ENABLE_FIREWD_COMMENT_CHECK N;
```

`/etc/fwknop/access.conf`, con permisos `600`. Copia `KEY_BASE64` y `HMAC_KEY_BASE64` de tu `~/.fwknoprc` y pégalas desde la sesión SSH que ya tienes abierta:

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

`CMD_CYCLE_CLOSE NONE` es intencionado: el cierre lo hace la caducidad del ipset. `REQUIRE_SOURCE_ADDRESS Y` obliga al cliente a meter una IP concreta dentro del paquete, en vez de «la que te llegue».

```bash
sudo chmod 600 /etc/fwknop/access.conf
sudo systemctl daemon-reload
sudo systemctl enable --now fwknopd
```

No hay que abrir nada en firewalld para el UDP 62201. Al arrancar, el journal de fwknopd dice dónde escucha:

```text
Sniffing interface: ens3
PCAP filter is: 'udp port 62201'
```

La zona ya descarta todo desde el paso 2, así que aquí no cambia el firewall. Aun así, arma la vuelta atrás y prueba desde **otra** terminal:

```bash
fwknop -n miservidor && ssh -p 65022 rocky@203.0.113.10
```

En el servidor, `journalctl -u fwknopd` muestra el paquete aceptado y el comando ejecutado:

```text
(stanza #1) SPA Packet from IP: 198.51.100.7 received with access source match
[198.51.100.7] (stanza #1) Running CMD_CYCLE_OPEN command: /usr/bin/firewall-cmd --ipset=ssh_spa --add-entry=198.51.100.7
```

Si entras, cancela la vuelta atrás. Si venías del paso 3, retira knockd y su ipset, y guarda la foto:

```bash
sudo systemctl disable --now knockd
F="sudo firewall-cmd --permanent"
$F --zone=public --remove-rich-rule='rule family=ipv4 source ipset=ssh_knock port port=65022 protocol=tcp accept'
$F --delete-ipset=ssh_knock
sudo firewall-cmd --reload
```

La prueba que importa es reenviar un paquete SPA ya usado. Capturé uno válido, esperé a que caducara la autorización y lo reenvié idéntico: el puerto siguió cerrado y fwknopd lo rechazó igual que en Ubuntu:

```text
Replay detected from source IP: 198.51.100.7, Destination proto/port: 17/62201, ...
```

Para no escribir `fwknop` antes de cada `ssh`, `ProxyCommand` en `~/.ssh/config` funciona igual que en Ubuntu, cambiando el usuario por `rocky`. La receta, y qué clientes (Termius, SecureCRT, PuTTY…) pueden llamar a la puerta, están en la [página de Ubuntu](port_knocking.md#llamar-sin-pensar-proxycommand).

## Reinicio y un detalle que queda

Un temporizador de `systemd-run` no sobrevive a un reinicio, así que para reiniciar dejé armada una unit de rescate persistente: abre el 65022 a todos si nadie la desactiva 5 minutos después del arranque (la explico en [Vuelta atrás automática](../linux/vuelta_atras_automatica.md#y-si-reinicias-una-unit-de-rescate)). No hizo falta. A las 11:15:04 UTC ya había entrado con SPA: firewalld, fwknopd y `sshd` habían arrancado solos, SELinux seguía en `Enforcing` y la zona tenía el destino `DROP` y solo la regla del ipset. Después desactivé el rescate y lo borré.

Un detalle que queda: aunque no se use, fwknopd crea al arrancar su cadena `FWKNOP_INPUT` en una `table ip filter` de iptables-nft. Su política es aceptar, así que no abre ni cierra nada, pero aparece en `nft list tables` y conviene saber de dónde sale.

## Troubleshooting

| Síntoma | Causa | Comprobación |
|---|---|---|
| `sshd` activo pero el puerto nuevo no escucha | SELinux no permite ese puerto a `sshd` | `journalctl -u sshd` (`Bind to port ... Permission denied`); `semanage port -a -t ssh_port_t -p tcp 65022` |
| «Funciona» pero desde fuera no entras | Probaste desde la sesión abierta (conexión establecida) | Prueba siempre desde una terminal nueva |
| `sudo` no encuentra tus scripts | El `secure_path` de RHEL no incluye `/usr/local/sbin` | Llámalos con la ruta completa |
| knockd o fwknopd no arrancan tras instalarlos | systemd no ha recargado las units nuevas | `systemctl daemon-reload` y volver a arrancar |
| fwknopd termina nada más arrancar | Falla su prueba de comentarios con `firewall-cmd --direct` | `ENABLE_FIREWD_COMMENT_CHECK N;` en `fwknopd.conf` |
| fwknopd acepta el SPA pero no entras | Modo nativo `--direct`: la zona de firewalld lo descarta igual | `CMD_CYCLE_OPEN` con un ipset de firewalld |
| `nmap` ve los puertos `closed` | Zona con el destino por defecto (rechaza) | `firewall-cmd --permanent --zone=public --set-target=DROP` |
| knockd o fwknopd no ven nada | Escuchan en `eth0`, que no existe | `Interface =` o `PCAP_INTF` con el nombre de `ip -br a` |

## Buenas prácticas

- **La vuelta atrás, antes de cada cambio.** En RHEL, con `/etc/firewalld` y `restorecon` dentro de la foto.
- **SELinux se queda en `Enforcing`.** Etiqueta el puerto con `semanage`; pasar a `Permissive` para salir del paso deja el servidor peor que antes.
- **El cierre, en el firewall.** ipsets con `timeout` en vez de comandos de cierre: si el demonio muere, nada queda abierto.
- **Revisa Cockpit.** Si no lo usas, fuera de la zona; si lo usas, que tampoco quede expuesto.
- **IPv6, a propósito.** El ipset y la regla de esta página son de IPv4. Con la zona en `DROP`, por IPv6 el 65022 no se abre; si necesitas entrar por IPv6, hace falta un ipset y una regla para IPv6, que no he probado.
- **SSH sigue bien configurado.** Claves, sin contraseña, sin `root`: si alguien consigue llamar, sigue sin poder entrar.

## Referencias

- [SSH invisible con port knocking y SPA (knockd y fwknop)](port_knocking.md), la versión para Ubuntu · [Vuelta atrás automática](../linux/vuelta_atras_automatica.md) · [Seguridad SSH](../linux/ssh_security.md)
- `man firewall-cmd` (ipsets y `--set-target`), `man firewalld.ipset`, `man firewalld.richlanguage`, `man semanage-port`
- `man knockd`, `man fwknopd`
- [EPEL: documentación de Fedora](https://docs.fedoraproject.org/en-US/epel/)
- [fwknop: documentación y tutorial de SPA](https://www.cipherdyne.org/fwknop/docs/fwknop-tutorial.html) · [repositorio](https://github.com/mrash/fwknop)
