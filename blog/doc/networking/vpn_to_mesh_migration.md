---
title: "Pasar de OpenVPN o IPsec a una malla con las dos redes encendidas"
description: "Cómo migrar por fases a WireGuard o ZeroTier manteniendo la VPN antigua hasta que la nueva responda, y qué errores dejan a la gente sin acceso"
updated: 2026-12-26
---

Todo el mundo entra por el mismo servidor de OpenVPN. Cada alta son certificados nuevos, cada subred que cambia son rutas que tocar y, cuando ese equipo tiene un mal día, lo tiene la empresa entera. La malla suena bien: los nodos se hablan entre sí y el concentrador deja de ser el paso obligado.

Instalar WireGuard lleva poco. Lo delicado es cambiar la vía de acceso a unas máquinas a través de esa misma vía.

## Antes de instalar nada

Haz la lista de quién usa la VPN actual y para qué. Las que se olvidan suelen ser las conexiones que no son personas: el backup que entra de noche, la monitorización, el proveedor con un túnel IPsec. Apunta también cuánto tarda hoy un `ping` y cuánto da un `iperf3` entre los extremos importantes, porque sin esa medida no podrás decir después si has mejorado.

Luego hay que elegir. Con WireGuard tienes el control y todo se configura a mano: cada máquina nueva es un cambio en los demás pares, y en WireGuard no hay usuarios, solo claves públicas. Para un puñado de servidores que casi no cambian, me parece la opción limpia. Si la gente entra y sale y quieres que se identifiquen con vuestro proveedor, ZeroTier tiene un controlador que lo gestiona y admite [SSO por OIDC](https://docs.zerotier.com/sso).

## Las dos a la vez

La regla de toda la migración es que la VPN antigua sigue encendida mientras montas la nueva. La malla usa su propio rango de direcciones, convive sin problema y los usuarios no se enteran.

Un primer par en el servidor:

```bash
sudo apt install -y wireguard
sudo sh -c 'umask 077; wg genkey | tee /etc/wireguard/privatekey | wg pubkey > /etc/wireguard/publickey'
```

Y la configuración, en `/etc/wireguard/wg0.conf`, que también debe quedar legible solo por root:

```ini
[Interface]
PrivateKey = <CLAVE_PRIVADA_DEL_SERVIDOR>
Address = 10.0.0.1/24
ListenPort = 51820

[Peer]
PublicKey = <CLAVE_PUBLICA_DEL_CLIENTE>
AllowedIPs = 10.0.0.2/32
```

Se levanta con `sudo systemctl enable --now wg-quick@wg0`. Si el equipo está detrás de un NAT y tiene que recibir conexiones, añade [`PersistentKeepalive = 25`](https://www.wireguard.com/quickstart/) en su par.

Con ZeroTier es instalar el agente y ejecutar `zerotier-cli join <NETWORK_ID>`. Ojo con la opción `allowDefault` que aparece en muchas recetas: hace que [todo el tráfico del equipo pueda salir por la red](https://docs.zerotier.com/cli). En un servidor al que entras por su IP pública, es una buena forma de perder la sesión. Déjala como viene salvo que sepas que quieres eso.

## Mover, comprobar y solo entonces apagar

Migra por grupos, empezando por el que pueda quejarse sin que pase nada. Para cada servicio que usaban por la VPN antigua, pruébalo entrando por la dirección de la malla: SSH, la base de datos, la intranet. Un `ping` que responde no garantiza que el puerto esté abierto en el cortafuegos para la interfaz nueva.

Cuando un grupo lleve unos días sin incidencias, el siguiente. Si algo falla y las conexiones van a ratos, mira el último handshake con `sudo wg show` y prueba la MTU. Dentro de un túnel con MTU 1420, el ping sin fragmentar que debe pasar es de 1392 bytes:

```bash
ping -M do -s 1392 10.0.0.2
```

El corte final tiene un orden que no admite cambios: copiar las configuraciones antiguas, comprobar que los equipos responden por la malla y, solo si responden, apagar OpenVPN o IPsec.

```bash
ping -c 3 10.0.0.2 && sudo systemctl disable --now openvpn@server
```

Muchos guiones de migración hacen lo contrario: paran lo viejo, levantan lo nuevo y comprueban al final. Si lo nuevo no sube, ya no tienes por dónde entrar a arreglarlo. Ejecútalo desde una consola, o por una ruta que no dependa de la VPN que vas a apagar, y deja escrito el comando de vuelta atrás antes de empezar.

No desinstales la antigua ese día. Apagada y con su configuración intacta, se recupera con un `systemctl enable --now`.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

- [El plan completo por fases, con los scripts y las alertas](https://docs.frikiteam.es/doc/networking/vpn_to_mesh_migration/)
- [WireGuard en Linux](../linux/wireguard.md)
- [ZeroTier: instalación y configuración](zerotier.md)
