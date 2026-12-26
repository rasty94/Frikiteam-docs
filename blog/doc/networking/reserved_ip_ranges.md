---
title: "Qué rango privado poner en tu red para que la VPN no choque"
description: "192.168.1.0/24 funciona hasta que te conectas desde otra red igual. Cómo elegir un bloque privado, esquivar el de Docker y reconocer si estás detrás de CGNAT."
updated: 2026-12-26
---

Estás fuera de casa, levantas la VPN y quieres entrar en el NAS, que está en `192.168.1.20`. No llegas. La red del hotel también es `192.168.1.0/24`, así que tu portátil cree que el NAS está allí mismo, en la habitación de al lado.

Con las direcciones privadas cada red es libre de usar las mismas, y muchísimas usan las que traía el router. Para que no te pase, basta con elegir bien una vez.

## Los tres bloques que puedes usar

La [RFC 1918](https://www.rfc-editor.org/rfc/rfc1918) reserva tres para redes internas, y no hace falta pedirlos a nadie:

- `10.0.0.0/8`
- `172.16.0.0/12`, que va de `172.16.0.0` a `172.31.255.255`
- `192.168.0.0/16`

Yo elegiría un `/24` poco obvio dentro de `10.0.0.0/8`, con un segundo y un tercer número que no sean 0 ni 1: algo como `10.73.20.0/24`. No hay garantía de no coincidir nunca, pero las probabilidades bajan mucho. Si vas a tener varias sedes o VLAN, reserva desde el principio un bloque mayor (`10.73.0.0/16`) y reparte de ahí.

## Antes de decidir, mira lo que ya está cogido

```bash
ip route
```

Si tienes Docker en la máquina, verás redes que no has configurado tú. [Por defecto reparte subredes](https://docs.docker.com/engine/network/) desde `172.17.0.0/16` hasta `172.31.0.0/16` y, cuando se le acaban, trozos de `192.168.0.0/16`. Si tu oficina o tu VPN usan uno de esos, el contenedor gana y la red remota desaparece.

Puedes acotar de dónde coge en `/etc/docker/daemon.json`:

```json
{
  "default-address-pools": [
    { "base": "10.200.0.0/16", "size": 24 }
  ]
}
```

Si el fichero ya existe, añade la clave sin borrar el resto. Hace falta reiniciar Docker, lo que puede parar tus contenedores, y las redes que ya estaban creadas conservan su rango hasta que las recrees.

Para saber por dónde saldría un paquete concreto, pregúntaselo al sistema:

```bash
ip route get 10.73.20.10
```

## Los que parecen privados y no son tuyos

Si la IP de la interfaz WAN de tu router está entre `100.64.0.0` y `100.127.255.255`, tu operador te tiene detrás de CGNAT, un NAT compartido con otros clientes. Abrir puertos en tu router no servirá de nada, porque hay otro NAT delante que no controlas. Las salidas son pedir una IP pública o usar una VPN que no necesite puertos abiertos. Ese `100.64.0.0/10` está reservado para operadores por la [RFC 6598](https://www.rfc-editor.org/rfc/rfc6598), y [Tailscale también reparte direcciones de ahí](https://tailscale.com/kb/1015/100.x-addresses), así que no lo uses en tu LAN.

Una `169.254.x.x` en un equipo quiere decir que pidió dirección por DHCP y nadie le contestó. Se arregla en el DHCP, no poniendo rutas.

Y para escribir documentación o ejemplos están `192.0.2.0/24`, `198.51.100.0/24` y `203.0.113.0/24`. Úsalos ahí en lugar de una IP real.

En IPv6 el equivalente a las privadas son las ULA, que en la práctica empiezan por `fd`. Genera los 40 bits siguientes al azar, como pide la [RFC 4193](https://www.rfc-editor.org/rfc/rfc4193), y evitarás el `fd00::/48` que pondría cualquiera.

La configuración de Docker de este artículo no está probada en una máquina.

## Para seguir

Si tienes que trocear tu bloque, sigue con [VLSM](vlsm_profundidad.md). El listado de rangos reservados, con sus RFC y la configuración en Cisco, netplan y Windows, está en la [página completa de rangos reservados](https://docs.frikiteam.es/doc/networking/reserved_ip_ranges/).
