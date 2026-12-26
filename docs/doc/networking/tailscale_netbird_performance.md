---
title: "Tailscale vs NetBird: cómo medir el rendimiento en tu red"
description: "Qué cambia entre Tailscale y NetBird en el camino de los datos y cómo medir latencia, throughput y CPU en tus propias máquinas"
tags: ['networking', 'vpn', 'benchmarks']
difficulty: intermediate
estimated_time: 4 min
category: Redes
status: published
prerequisites: [docker, linux-basics]
updated: 2026-12-26
last_reviewed: 2026-12-26
---

# Tailscale vs NetBird: rendimiento

Tailscale y NetBird usan WireGuard por debajo, pero eso no significa que rindan igual en tu red. Esta página **no publica cifras**: dependen del hardware, del kernel, de la ruta entre tus máquinas y de si la conexión es directa o va por un relay. Aquí tienes qué cambia entre ambos y cómo medirlo tú.

## 🔍 Qué cambia en el camino de los datos

| | Tailscale | NetBird |
|---|---|---|
| WireGuard en Linux | `wireguard-go`, en espacio de usuario | Módulo del kernel si está disponible; si no, espacio de usuario |
| Sin conexión directa | Peer relay o servidores DERP | Servicio Relay (WebSocket, desde v0.29.0, en sustitución de TURN) |
| Plano de control propio | Con Headscale, un proyecto independiente | Sí, el proyecto publica sus servidores |

Fuentes: [wireguard-go en Tailscale](https://tailscale.com/blog/more-throughput), [código de NetBird](https://github.com/netbirdio/netbird/blob/main/client/iface/iface_new_linux.go), [relays de Tailscale](https://tailscale.com/kb/1232/derp-servers), [cómo funciona NetBird](https://docs.netbird.io/about-netbird/how-netbird-works).

## 🧪 Metodología

Mide con las dos herramientas sobre el mismo par de máquinas, a la misma hora y **una cada vez**: ambas reparten direcciones del rango `100.64.0.0/10` y Tailscale descarta en Linux el tráfico de ese rango que no llegue por su interfaz ([choque con otras VPN](https://tailscale.com/kb/1105/other-vpns)). Antes de medir, comprueba si la conexión es directa o por relay: comparar una directa con una retransmitida no dice nada de la herramienta.

```bash
tailscale ping <peer>      # indica si responde directo o por relay
netbird status -d          # "Connection type: P2P" o "Relayed"
```

## 🛠 Scripts de Benchmark

### Setup de Entorno

```bash
#!/bin/bash
# setup_benchmark.sh

sudo apt update
sudo apt install -y iperf3 sysstat

# Instalar Tailscale y NetBird (no los conectes a la vez)
curl -fsSL https://tailscale.com/install.sh | sh
curl -fsSL https://pkgs.netbird.io/install.sh | sh
```

### Script de Medición

```bash
#!/bin/bash
# benchmark.sh <IP del peer en la VPN activa>
# El peer necesita `iperf3 -s`
set -euo pipefail
target="$1"

ping -c 20 "$target"             # latencia
iperf3 -c "$target" -t 30        # TCP, un flujo
iperf3 -c "$target" -t 30 -P 10  # TCP, diez flujos
iperf3 -c "$target" -t 30 -R     # sentido inverso
```

Mientras corre `iperf3`, mira la CPU en los dos extremos con `mpstat -P ALL 1`. Repite varias veces y anota versión de cada cliente, kernel, hardware y tipo de conexión; sin eso el resultado no se puede comparar.

## 🎯 Cómo decidir

Si las dos dan la latencia y el throughput que necesitas, decide por lo demás: quién opera el plano de control, cómo se integra con tu proveedor de identidad y qué permiten sus políticas de acceso.

## 🔗 Referencias

- [Tailscale Documentation](https://tailscale.com/kb/)
- [NetBird Documentation](https://docs.netbird.io/)
- [WireGuard Performance](https://www.wireguard.com/performance/)
- [VPN Overlay Networks Comparison](https://docs.frikiteam.es/doc/networking/vpn_overlay_comparison/)

- [VPN Overlay Networks Comparison](https://docs.frikiteam.es/en/doc/networking/vpn_overlay_comparison/)
- [Tailscale: instalación y configuración básica](tailscale.md)
- [NetBird: instalación y configuración básica](netbird.md)
- [Comparación VPN Overlay: Tailscale vs NetBird vs ZeroTier](vpn_overlay_comparison.md)
