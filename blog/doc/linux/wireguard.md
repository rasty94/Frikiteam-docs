---
title: "Entra en tu casa desde fuera sin publicar ningún panel: WireGuard a mano"
description: "Dos pares de claves, dos ficheros y un puerto UDP para llegar a Proxmox, Grafana o el NAS desde fuera. Y dónde mirar cuando no hay handshake."
updated: 2026-12-26
---

Estás fuera y necesitas mirar algo en el Proxmox de casa. La salida rápida es abrir el 8006 en el router, y a partir de ese minuto tienes un panel de administración delante de todo Internet.

Con WireGuard abres un solo puerto UDP que no contesta a quien no tenga clave, y entras a todo por dentro. Necesitas un Linux encendido en casa y que tu router pueda reenviarle ese puerto. Si tu operador te tiene detrás de CG-NAT no hay puerto que reenviar, y te irá mejor con [Tailscale](../networking/tailscale.md).

## Las claves

WireGuard no tiene usuarios ni certificados. Cada extremo tiene una clave privada, que no sale de su máquina, y una pública que le das al otro. Instala y genera el par en los dos lados, en el servidor de casa y en el portátil:

```bash
sudo apt install wireguard
umask 077
wg genkey | tee privatekey | wg pubkey > publickey
```

## El servidor de casa

`/etc/wireguard/wg0.conf`:

```ini
[Interface]
Address = 10.100.0.1/24
ListenPort = 51820
PrivateKey = <PRIVADA_DEL_SERVIDOR>

[Peer]
PublicKey = <PUBLICA_DEL_PORTATIL>
AllowedIPs = 10.100.0.2/32
```

Ponle permisos `600`, que lleva la clave dentro. La red `10.100.0.0/24` es inventada para el túnel y no debe coincidir con ninguna red en la que vayas a estar.

## El portátil

```ini
[Interface]
Address = 10.100.0.2/24
PrivateKey = <PRIVADA_DEL_PORTATIL>

[Peer]
PublicKey = <PUBLICA_DEL_SERVIDOR>
Endpoint = vpn.example.com:51820
AllowedIPs = 10.100.0.0/24, 192.168.10.0/24
PersistentKeepalive = 25
```

`AllowedIPs` es donde se entiende WireGuard. Es a la vez la tabla de rutas del túnel y un filtro: al enviar decide qué va por la VPN, y al recibir descarta lo que venga de una dirección que no esté en la lista. Aquí solo pasan por el túnel la red de la VPN y la de casa (`192.168.10.0/24`, pon la tuya). El resto sale por la conexión en la que estés.

`PersistentKeepalive` manda un paquete cada 25 segundos para que el NAT de la cafetería no olvide la conexión.

## Llegar al resto de la casa

Con lo anterior hablas con el servidor. Para alcanzar los demás equipos, el servidor tiene que reenviar paquetes:

```bash
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-wireguard.conf
sudo sysctl --system
```

Y falta el camino de vuelta, que es lo que más se olvida. El NAS recibe algo de `10.100.0.2` y no sabe por dónde contestar. Lo limpio es añadir en el router una ruta estática: `10.100.0.0/24` a través del servidor WireGuard. Si tu router no deja, la [documentación](https://docs.frikiteam.es/doc/linux/wireguard/) tiene la alternativa con NAT, que funciona pero hace que en los registros de casa todo parezca venir del servidor.

Reenvía `51820/udp` en el router, ábrelo en el cortafuegos del servidor y levanta el túnel en los dos extremos. En el servidor, además, déjalo activado para los reinicios:

```bash
sudo wg-quick up wg0
sudo systemctl enable wg-quick@wg0   # solo en el servidor
```

## Si no conecta

Pruébalo desde fuera, con los datos del móvil, porque desde tu propia wifi muchos routers engañan. Luego ejecuta `sudo wg show`.

Si no aparece *latest handshake*, los paquetes no llegan o las claves están cruzadas. Comprueba que cada lado tiene la pública del otro. Con `sudo tcpdump -ni eth0 udp port 51820` en el servidor, usando tu interfaz, sabrás si llega algo: si no llega, es el router o el cortafuegos.

Si hay handshake pero no llegas a nada, mira `AllowedIPs` en los dos ficheros y la ruta de vuelta.

El día que pierdas el portátil, borra su bloque `[Peer]` y reinicia la interfaz. No hay nada más que revocar, y por eso conviene una clave por dispositivo.

Los ficheros siguen la [guía de WireGuard](https://www.wireguard.com/quickstart/) y la [página de manual de `wg-quick`](https://manpages.debian.org/stable/wireguard-tools/wg-quick.8.en.html); falta probarlos en una red real.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

La [página completa de WireGuard](https://docs.frikiteam.es/doc/linux/wireguard/) cubre el túnel entre dos sedes, DNS, MTU y más averías. Si prefieres que algo reparta las claves por ti, la [comparativa de VPN overlay](../networking/vpn_overlay_comparison.md).
