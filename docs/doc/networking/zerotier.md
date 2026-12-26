---
title: "ZeroTier: instalación y configuración básica"
description: "Instalación y configuración básica de ZeroTier: redes virtuales L2/L3 cifradas para conectar equipos y laboratorios distribuidos."
tags: ['networking', 'vpn']
updated: 2026-12-26
difficulty: advanced
estimated_time: 5 min
category: Redes
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Fundamentos de redes"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# ZeroTier: instalación y configuración básica

> ZeroTier proporciona redes virtuales L2/L3 fáciles de desplegar entre dispositivos.

## Arquitectura de ZeroTier

Hay dos piezas distintas. Los servidores raíz (el *planet*, que opera ZeroTier) ayudan a los nodos a encontrarse y retransmiten el tráfico cuando no hay camino directo. El controlador de la red, que puede ser el panel de ZeroTier o uno propio, decide quién es miembro, qué IP recibe y qué reglas y rutas se aplican. Con la conexión directa establecida, el tráfico va cifrado de nodo a nodo.

## Requisitos

- Debian/Ubuntu o equivalente con `curl` y `sudo`
- Acceso a `https://central.zerotier.com` (o `my.zerotier.com` en cuentas antiguas) o controlador propio

## Instalación

```bash
curl -s https://install.zerotier.com | sudo bash
```

Verifica servicio:

```bash
sudo zerotier-cli -v
sudo systemctl status zerotier-one
```

## Unirse a una red

1. Crea una red en `central.zerotier.com` (cuentas antiguas: `my.zerotier.com`; obtén el Network ID)
2. En el host, únete a la red con el ID:

```bash
sudo zerotier-cli join <NETWORK_ID>
```

3. Autoriza el miembro desde el panel (Members → Authorize)

4. Comprueba interfaz y conectividad:

```bash
ip -br a | grep zt
ping <peer_ip>
```

## Arranque y logs

```bash
sudo systemctl enable --now zerotier-one
journalctl -u zerotier-one -f
```

## Hardening y configuración útil

- Rutas gestionadas: define subredes en la red para que ZeroTier las instale automáticamente en los miembros autorizados.
- Reglas de flujo (Flow Rules) básicas para limitar tráfico, ejemplo mínimo (ping y SSH entre miembros). El motor no guarda estado, así que hay que dejar pasar también las respuestas:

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

- MTU: se define en la configuración de la red, en el controlador; por defecto es 2800.

### Override de systemd

```bash
sudo systemctl edit zerotier-one
```
Contenido:

```ini
[Unit]
After=network-online.target
Wants=network-online.target
```

Aplica:

```bash
sudo systemctl daemon-reload
sudo systemctl restart zerotier-one
```

## Notas

- Configura rutas administradas y asignación de IPs desde el panel
- Evita solapamiento de subredes con la red local

## Ejemplos con contenedores (Docker)

### Conectar tus contenedores a la VPN

- Opción 1 (host networking): ZeroTier con `--network host` crea interfaz `zt*` en el host.
- Opción 2 (sidecar): comparte namespace de red con tu app:

```bash
docker run -d --name zerotier \
  --cap-add NET_ADMIN --device /dev/net/tun \
  -v zt_state:/var/lib/zerotier-one \
  --network container:miapp \
  zerotier/zerotier:latest <NETWORK_ID>
```

- Opción 3 (enrutador en contenedor): habilita NAT en el contenedor ZeroTier para que una red Docker alcance la VPN (iptables MASQUERADE).

## Referencias

- [ZeroTier: documentación](https://docs.zerotier.com/)
- [Comparación VPN Overlay: Tailscale vs NetBird vs ZeroTier](vpn_overlay_comparison.md)
- [Comparativa rápida: NetBird vs Tailscale vs ZeroTier](compare.md)
- [Tailscale: instalación y configuración básica](tailscale.md)
- [NetBird: instalación y configuración básica](netbird.md)
- [Migración de VPN Tradicionales a Mesh Networking](vpn_to_mesh_migration.md)
