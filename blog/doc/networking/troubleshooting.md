---
title: "La VPN dice «conectado» y no llegas: dónde mirar"
description: "Cortafuegos, nombres, MTU, rutas que se pisan y arranque. Cada síntoma señala a un sitio distinto."
updated: 2026-12-26
---

El panel enseña los dos equipos en verde y aun así el SSH no entra, o entra y se queda colgado, o funcionaba hasta que reiniciaste. «Conectado» solo dice que el agente habla con la red. Lo que falle está en otra parte, y el síntoma te dice en cuál.

## No responde nada

Empieza por la dirección que la VPN le da al otro equipo, sin nombres de por medio:

```bash
ping <ip-del-peer>
nc -vz <ip-del-peer> 22
```

En Tailscale, `tailscale ping <peer>` es una pista muy buena: si él responde y el `ping` normal no, [el túnel funciona](https://tailscale.com/docs/reference/tailscale-cli) y algo está tirando los paquetes en un extremo, sea el cortafuegos del sistema o las reglas de acceso de la tailnet. Revisa los dos: `sudo nft list ruleset` (o `ufw status`) en el destino, y la política en el panel.

Si ni eso responde, mira `tailscale status` o `netbird status -d`, y apaga cualquier otra VPN que tengas encendida. Dos a la vez se pelean por las rutas y producen fallos que no tienen ninguna lógica.

## La IP funciona y el nombre no

Entonces la red está bien y el problema es de DNS. `resolvectl status` te dice qué servidor está resolviendo en cada interfaz. Comprueba que el cliente tiene permitido gestionar el DNS y que el nombre que escribes es el que la red publica.

## Conecta, pero se cuelga al mover datos

El SSH abre y se congela al listar un directorio grande; una web carga a medias. Lo pequeño pasa y lo grande no, así que sospecha del MTU:

```bash
ping -M do -s 1252 -c 3 <ip-del-peer>
ip link show
```

1252 es lo que cabe en un túnel de 1280, que es el valor de partida en Tailscale y en NetBird. Si falla, el camino por debajo admite menos todavía; baja el tamaño hasta que pase y ajusta el MTU de la interfaz de la VPN con `ip link set dev <interfaz> mtu <valor>`. ZeroTier parte de un MTU mayor, así que ahí hay más margen para bajar. Cómo hacer la cuenta está en [MTU y MSS](mtu_mss_values.md).

## Llegas al equipo, pero no a la red que hay detrás

Pregunta al kernel por dónde piensa salir:

```bash
ip route get 192.168.10.1
```

Si contesta con tu interfaz de casa o del wifi en vez de la de la VPN, o la ruta no ha llegado o la red en la que estás usa el mismo rango. Lo primero suele ser que la ruta no está aprobada en el panel o que un cliente Linux de Tailscale no la acepta ([cómo montarlo](tailscale.md)). Lo segundo se arregla cambiando uno de los dos rangos.

## Funcionaba hasta el reinicio

```bash
systemctl is-enabled tailscaled    # o netbird, o zerotier-one
journalctl -u tailscaled -b
```

Si el servicio no está habilitado, `sudo systemctl enable --now` y listo. Si arranca antes de que haya red y no se recupera solo, `sudo systemctl edit tailscaled` y añade:

```ini
[Unit]
After=network-online.target
Wants=network-online.target
```

`After` ordena y `Wants` hace que se intente alcanzar ese punto; hacen falta los dos. Aun así, [`network-online.target`](https://systemd.io/NETWORK_ONLINE/) no garantiza que haya internet, solo que la red local está configurada.

Si el equipo es remoto y vas a tocar la VPN por la que has entrado, ten a mano otra puerta. Los comandos de aquí no están probados en una máquina concreta.

## Para seguir

- [La lista de comprobaciones en la documentación](https://docs.frikiteam.es/doc/networking/troubleshooting/)
- [Cuando el problema es la velocidad](benchmarks.md)
