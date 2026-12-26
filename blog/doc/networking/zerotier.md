---
title: "Entrar en la máquina de casa sin abrir puertos, con ZeroTier"
description: "Dos equipos detrás de su router en la misma red virtual: instalar, autorizar, hacer ping y limitar qué puede hablar con qué."
updated: 2026-12-26
---

Tienes un mini PC en casa y quieres entrar por SSH desde fuera. Puedes abrir un puerto en el router y esperar a que nadie más llame, o puede que ni siquiera tengas IP pública que abrir.

ZeroTier resuelve esto metiendo los dos equipos en una red virtual. Cada uno recibe una IP privada de esa red y se hablan cifrados, directamente cuando pueden. Cuando no hay camino directo, el tráfico pasa por los servidores raíz de ZeroTier, más despacio.

## Crear la red y unir los equipos

Primero necesitas la red. Se crea en [central.zerotier.com](https://central.zerotier.com), o en `my.zerotier.com` si tu cuenta es de las antiguas, y de ahí sale un identificador de 16 caracteres. Ese panel es el controlador: decide quién entra. Mira antes los [planes](https://www.zerotier.com/pricing) para saber cuántos equipos te caben.

En cada máquina Linux, la instalación es una línea:

```bash
curl -s https://install.zerotier.com | sudo bash
```

Es un script remoto ejecutado como root. Si eso no te convence, la [página de descarga](https://www.zerotier.com/download/) ofrece una variante que verifica la firma GPG antes de ejecutar.

Después, únete con el identificador:

```bash
sudo zerotier-cli join <NETWORK_ID>
sudo zerotier-cli listnetworks
```

Verás `ACCESS_DENIED`. Es lo esperado: el equipo ha pedido entrar y nadie le ha dicho que sí. Vuelve al panel, busca el miembro y autorízalo. En unos momentos aparece una interfaz `zt…` con su IP.

```bash
ip -br a | grep zt
ping <ip_del_otro_equipo>
```

Si responde, ya puedes hacer `ssh usuario@<ip_del_otro_equipo>` desde cualquier sitio, sin tocar el router. Para que sobreviva a un reinicio, `sudo systemctl enable --now zerotier-one`. Si algo no va, `journalctl -u zerotier-one -f`.

## Que no hable todo con todo

Una red recién creada es como enchufar todos los equipos al mismo switch. Con dos máquinas tuyas da igual. En cuanto metes el portátil de otra persona, ya no.

Las reglas de flujo se editan en el panel. Este ejemplo deja pasar ping y conexiones nuevas solo al puerto 22:

```text
# Solo IPv4, ARP e IPv6
drop not ethertype ipv4 and not ethertype arp and not ethertype ipv6;
accept ethertype arp;
accept ipprotocol icmp4;
accept ipprotocol icmp6;
# Conexiones nuevas solo al puerto 22
accept ipprotocol tcp and dport 22;
drop chr tcp_syn and not chr tcp_ack;
# Respuestas y conexiones ya abiertas
accept ipprotocol tcp;
drop;
```

La parte rara tiene explicación. El [motor de reglas](https://docs.zerotier.com/rules/) no guarda estado, así que no sabe que un paquete es la respuesta a tu SSH. Si solo aceptas el puerto 22 de destino, la vuelta se pierde. Por eso se cortan únicamente los intentos de conexión nueva y se deja pasar el resto de TCP. El UDP queda fuera, DNS incluido; añádelo si lo necesitas.

Este conjunto de reglas no está probado en una red real: compruébalo con tus equipos antes de fiarte de él.

## Si lo tuyo son contenedores

Puedes darle la red a un contenedor concreto sin instalar nada en el host. La [imagen oficial](https://hub.docker.com/r/zerotier/zerotier) comparte la red de tu aplicación:

```bash
docker run -d --name zerotier \
  --cap-add NET_ADMIN --device /dev/net/tun \
  -v zt_state:/var/lib/zerotier-one \
  --network container:miapp \
  zerotier/zerotier:latest <NETWORK_ID>
```

El volumen guarda la identidad del nodo. Sin él, cada contenedor nuevo es un miembro nuevo que tienes que volver a autorizar.

## Cuándo elegiría otra cosa

ZeroTier se comporta como una red Ethernet, y eso es lo que lo distingue: si necesitas que un protocolo vea a los demás equipos como en una LAN, encaja. Si lo único que quieres es SSH y un par de servicios entre tus máquinas, [Tailscale](tailscale.md) o [NetBird](netbird.md) merecen una prueba, porque sus permisos se escriben pensando en usuarios y servicios y no en paquetes.

Hay una cosa más a vigilar: si usas rutas gestionadas para llegar a la red de casa, evita que sus direcciones se solapen con las de la red desde la que te conectas.

## Para seguir

La [página de ZeroTier en la documentación](https://docs.frikiteam.es/doc/networking/zerotier/) recoge los ajustes de arranque y las notas. Para decidir entre las tres, está la [comparativa de VPN overlay](vpn_overlay_comparison.md).
