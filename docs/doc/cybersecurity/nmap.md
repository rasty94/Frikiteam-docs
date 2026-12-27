---
title: "nmap para auditar tu propia red"
description: "Usar nmap en defensa: inventario de equipos, puertos abiertos, versiones de servicios, comparación con ndiff contra una foto aprobada, ejecución programada y contraste con ss."
keywords: "nmap, ndiff, inventario de red, puertos abiertos, versiones, ss, auditoría, systemd timer, red doméstica"
tags: ['cybersecurity', 'networking', 'hardening']
updated: 2026-12-27
difficulty: beginner
estimated_time: 15 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-27
prerequisites:
  - "Una red propia o permiso por escrito para escanearla"
  - "Terminal con sudo"
  - "Nociones de IP, puertos TCP y UDP"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# nmap para auditar tu propia red

## El problema

En casa o en una oficina pequeña se van sumando cosas: una tele, un enchufe, un NAS, una máquina virtual de prueba, un contenedor que publica un puerto. Pasado un año nadie sabe qué hay conectado ni qué está escuchando. No puedes proteger lo que no tienes apuntado.

`nmap` responde desde la red a tres preguntas: qué equipos hay, qué puertos tienen abiertos y qué parece estar detrás de cada uno. Con `ndiff` respondes a la cuarta, que es la útil a largo plazo: qué ha cambiado.

!!! danger "Solo redes propias o con permiso"
    Escanea únicamente equipos que administras o sobre los que tienes autorización expresa. La red de la comunidad, la del trabajo sin encargo, la de un hotel o una IP ajena en internet no lo son. Las consecuencias legales dependen del país; nmap las trata en su [página sobre cuestiones legales](https://nmap.org/book/legal-issues.html). Un escaneo también puede molestar a equipos embebidos frágiles: la primera vez, hazlo cuando una incidencia no te duela.

Esta página es el uso defensivo. Las fases de un pentest y lo que viene después de encontrar un servicio están en [Pentesting Básico](pentesting_basico.md).

## 📋 Tabla de Contenidos

- [Instalación](#instalacion)
- [Inventario de equipos](#inventario-de-equipos)
- [Puertos abiertos](#puertos-abiertos)
- [Qué significa cada estado](#que-significa-cada-estado)
- [Versiones de los servicios](#versiones-de-los-servicios)
- [Contrastar con ss](#contrastar-con-ss)
- [Comparar con ndiff](#comparar-con-ndiff)
- [Programarlo](#programarlo)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Instalación

```bash
sudo apt install nmap ndiff   # Debian y Ubuntu: ndiff va en su propio paquete
brew install nmap             # macOS con Homebrew
```

En otras distribuciones el nombre del paquete de `ndiff` puede variar; compruébalo con tu gestor de paquetes.

## Inventario de equipos

Averigua primero cuál es tu subred (`ip -br addr` en Linux, `ifconfig` en macOS). Los ejemplos usan `192.168.1.0/24`: cámbiala por la tuya.

```bash
sudo nmap -sn 192.168.1.0/24
```

`-sn` descubre equipos sin escanear puertos. Usa `sudo`: en la red local, con privilegios, nmap pregunta por ARP, a lo que un equipo tiene que contestar aunque su firewall ignore los pings, y además obtienes la dirección MAC y el fabricante asociado. Sin privilegios solo intenta conexiones TCP a los puertos 80 y 443, y se le escapan equipos.

ARP no cruza routers. Cada VLAN o subred se escanea por separado, y desde fuera de ella no verás las MAC.

Con el resultado, haz una lista: IP, MAC, qué es y quién lo mantiene. Lo que no sepas identificar es el primer trabajo. Ten en cuenta que móviles y portátiles dormidos pueden no aparecer, y que muchos usan MAC aleatoria en cada red.

## Puertos abiertos

```bash
sudo nmap -sS 192.168.1.10              # los 1000 puertos TCP más habituales
sudo nmap -sS -p- 192.168.1.10          # los 65535
sudo nmap -sU --top-ports 100 192.168.1.10   # los 100 UDP más habituales
sudo nmap -sS -p 22,80,443 192.168.1.0/24    # puertos concretos en toda la red
```

`-sS` (SYN) no completa la conexión y necesita privilegios. Sin `sudo`, nmap usa `-sT`, que sí la completa.

El escaneo por defecto **no mira todos los puertos**. Un panel de administración en el 8006 o el 9443 puede quedar fuera, así que de vez en cuando lanza `-p-` contra los equipos que importan.

UDP es lento y ambiguo: un puerto que no contesta puede estar abierto o filtrado. Limítate a los habituales.

Si tu red tiene IPv6, un equipo puede escuchar ahí cosas que no escucha en IPv4, o tener reglas de firewall distintas. Se escanea aparte, dirección a dirección:

```bash
sudo nmap -6 -sS 2001:db8::10
```

## Qué significa cada estado

| Estado | Significado |
|---|---|
| `open` | Hay una aplicación aceptando conexiones |
| `closed` | El equipo responde, pero nadie escucha en ese puerto |
| `filtered` | Un filtro impide saber si está abierto |
| `open\|filtered` | No se distingue (típico en UDP) |

Añade `--reason` para ver en qué respuesta se basa nmap, y `--open` para mostrar solo lo abierto.

El resultado depende de **desde dónde** miras. Un firewall puede dejar pasar a tu portátil y bloquear a la red de invitados. Escanea desde el sitio que te preocupa.

## Versiones de los servicios

```bash
sudo nmap -sS -sV 192.168.1.10
```

`-sV` habla con cada puerto abierto para identificar el servicio. Sin él, el nombre de la columna `SERVICE` sale de una tabla de puertos habituales y puede no tener nada que ver con lo que hay.

La versión es una pista, no un veredicto. Distribuciones como Debian o RHEL aplican parches de seguridad sin cambiar el número de versión visible, así que un número antiguo no demuestra que sea vulnerable. Compruébalo en el equipo con el gestor de paquetes o con un [escáner de vulnerabilidades](escaneo_vulnerabilidades.md).

Por defecto, la detección de versiones se salta el puerto TCP 9100, porque algunas impresoras imprimen lo que reciben ahí.

## Contrastar con ss

`nmap` ve lo que se alcanza desde fuera; `ss` ve lo que escucha por dentro. Cruzarlos es lo que descubre los errores. En el equipo Linux que has escaneado:

```bash
sudo ss -tlnp    # TCP en escucha, con el proceso
sudo ss -ulnp    # UDP
```

Mira la columna de dirección local. `127.0.0.1` o `[::1]` solo se alcanza desde el propio equipo; `0.0.0.0`, `[::]` o `*` significa todas las interfaces.

| `ss` | `nmap` desde otro equipo | Lectura |
|---|---|---|
| Escucha en todas | `open` | Expuesto. ¿Tiene que estarlo? |
| Escucha en todas | `filtered` | El firewall lo tapa; si el firewall cae, queda expuesto |
| Escucha en `127.0.0.1` | `closed` | Correcto, solo local |
| No escucha nada | `open` | Algo reenvía el puerto (NAT de contenedores o del firewall), o no es el equipo que crees |

Los puertos publicados por Docker merecen atención: se gestionan con reglas NAT propias y pueden saltarse lo que creías haber cerrado con `ufw`. Ver [Seguridad en Docker](../docker/docker_security.md).

Para cerrar lo que sobra, lo mejor es parar el servicio o atarlo a `127.0.0.1`. El firewall es la segunda capa: [nftables y fail2ban](nftables_fail2ban.md).

!!! note "No escanees un equipo desde sí mismo"
    El tráfico no sale por la tarjeta de red y las reglas de entrada no se evalúan igual. Usa otra máquina.

## Comparar con ndiff

Guarda una foto en XML y compárala con la siguiente, hecha **con las mismas opciones y desde el mismo equipo**:

```bash
sudo nmap -sS -sV -oX base.xml 192.168.1.0/24
# días después
sudo nmap -sS -sV -oX hoy.xml 192.168.1.0/24
ndiff base.xml hoy.xml
```

Las líneas con `-` estaban en la primera foto y no en la segunda; las que llevan `+` son nuevas. `ndiff` avisa de cambios en equipos, puertos, versiones de servicio y detección de sistema operativo. `-v` incluye también lo que no cambia y `--xml` da salida para procesar.

El código de salida sirve para automatizar: 0 si no hay diferencias, 1 si las hay y 2 ante un error, como un fichero que no existe.

`-oA prefijo` guarda a la vez el formato normal, el XML y el *grepable*, útil si además quieres leer el resultado.

## Programarlo

Comparar contra la foto del día anterior hace que un cambio se avise una vez y desaparezca. Es mejor comparar contra una **foto aprobada**: el aviso se repite hasta que lo revisas.

```bash
#!/usr/bin/env bash
# /usr/local/sbin/foto-red.sh
set -euo pipefail

RED="${RED:-192.168.1.0/24}"            # tu red
DIR="${DIR:-/var/lib/foto-red}"
OPCIONES="${OPCIONES:--sS -sV}"

mkdir -p "$DIR"
hoy="$DIR/$(date +%F_%H%M%S).xml"
# shellcheck disable=SC2086
nmap $OPCIONES -oX "$hoy" "$RED" > /dev/null

if [ ! -f "$DIR/base.xml" ]; then
    cp "$hoy" "$DIR/base.xml"
    echo "Foto base creada en $DIR/base.xml. Revísala."
    exit 0
fi

rc=0
cambios=$(ndiff "$DIR/base.xml" "$hoy") || rc=$?
case $rc in
    0) echo "Sin cambios" ;;
    1) echo "Cambios respecto a la base (foto: $hoy)"; echo "$cambios" ;;
    *) echo "ndiff ha fallado" >&2; exit "$rc" ;;
esac
```

Se ejecuta como root, por el ARP y el escaneo SYN, con un timer de systemd:

```ini
# /etc/systemd/system/foto-red.service
[Unit]
Description=Comparar la red con la foto aprobada
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
ExecStart=/usr/local/sbin/foto-red.sh
```

```ini
# /etc/systemd/system/foto-red.timer
[Unit]
Description=Foto semanal de la red

[Timer]
OnCalendar=weekly
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
sudo chmod 700 /usr/local/sbin/foto-red.sh
sudo systemctl daemon-reload
sudo systemctl enable --now foto-red.timer
sudo systemctl start foto-red.service        # primera ejecución: crea la base
journalctl -u foto-red.service
```

El resultado queda en el journal, y nadie lee el journal por gusto: envía la salida a donde mires (correo, Telegram, tu monitorización). Cuando un cambio sea legítimo, copia la foto nueva sobre `base.xml`. Las fotos son un mapa de tu red, así que no las subas a un repositorio público. Más sobre timers en [Systemd](../linux/systemd.md).

## Troubleshooting

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| Faltan equipos en `-sn` | Sin `sudo`, otra subred o equipo dormido | Usa `sudo`, escanea cada subred y repite |
| `Host seems down` en un equipo que existe | No contesta a las sondas de descubrimiento | Añade `-Pn` |
| Todo sale `filtered` | Un firewall descarta las sondas | Escanea desde otro punto y compara con `ss` |
| El escaneo no termina | `-p-` o `-sU` contra toda la red | Acota puertos y equipos |
| `ndiff` marca cambios cada vez | Equipos que entran y salen, IP por DHCP | Reserva IP en el router o escanea solo los fijos |
| `ndiff: command not found` | Paquete aparte | Instala `ndiff` |

## Buenas prácticas

- **Permiso primero.** Si la red no es tuya, por escrito.
- **Mismas opciones en cada foto**, o `ndiff` comparará cosas distintas.
- **Un puerto abierto necesita dueño.** Si nadie sabe para qué está, se cierra.
- **Aprueba la base a conciencia**: si ya contiene algo que no debería, no avisará nunca.
- **No te fíes de una sola vista**: nmap desde fuera y `ss` por dentro.

## Referencias

- [Nmap Reference Guide](https://nmap.org/book/man.html)
- [Descubrimiento de equipos](https://nmap.org/book/man-host-discovery.html) · [Estados de los puertos](https://nmap.org/book/man-port-scanning-basics.html)
- [Detección de versiones](https://nmap.org/book/man-version-detection.html)
- [Manual de ndiff](https://nmap.org/book/ndiff-man.html)
- [Pentesting Básico](pentesting_basico.md) · [Escaneo de vulnerabilidades](escaneo_vulnerabilidades.md)
- [nftables y fail2ban](nftables_fail2ban.md) · [Systemd](../linux/systemd.md)
