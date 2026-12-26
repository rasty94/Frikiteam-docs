---
title: "No contesta al ping: mira primero la tabla de vecinos"
description: "ARP en IPv4 y NDP en IPv6 deciden si dos máquinas de la misma red llegan a hablarse. Cómo leer lo que saben y por qué no conviene bloquear todo ICMP."
updated: 2026-12-26
---

Acabas de dar de alta una máquina, está enchufada a la misma red que la tuya y el ping no contesta. Es tentador ponerse a revisar rutas y firewalls. Antes hay una pregunta más básica: ¿sabe tu equipo a qué tarjeta de red tiene que entregar el paquete?

Dentro de una red local no se envía a una IP, se envía a una dirección MAC. Averiguar qué MAC corresponde a cada IP es trabajo de ARP en IPv4 y de NDP en IPv6, y el resultado queda apuntado en una tabla que puedes leer.

## Lo que dice la tabla

Haz el ping y, justo después, mira:

```bash
ip neigh show      # IPv4 e IPv6
ip -6 neigh show   # solo IPv6
```

Cada línea lleva un estado al final. `REACHABLE` o `STALE` significan que hay una MAC aprendida (`STALE` solo dice que hace un rato que no se confirma, y es normal). Si ves `INCOMPLETE` o `FAILED`, tu equipo ha preguntado y no le han contestado. Los estados están descritos en [ip-neighbour(8)](https://man7.org/linux/man-pages/man8/ip-neighbour.8.html).

Con un `FAILED`, deja el firewall para luego y mira lo de abajo: que la otra máquina esté encendida, que la IP sea la que crees, que las dos estén en la misma VLAN y en la misma subred. Con una MAC aprendida y sin respuesta al ping, en cambio, la red local funciona y el sospechoso es un firewall en el destino.

Hay un tercer caso incómodo: la MAC que aparece no es la de la máquina que esperas. Suele ser otra con la misma IP. Si no encuentras ninguna y es la puerta de enlace la que ha cambiado de MAC, piensa en suplantación de ARP, donde alguien responde haciéndose pasar por otro. Puedes ver las preguntas y respuestas pasar con:

```bash
sudo tcpdump -n -i eth0 arp
```

En una red que gestionas, eso se frena en el switch, con DHCP snooping y Dynamic ARP Inspection.

## ARP pregunta a todos, NDP afina

ARP lanza un broadcast («¿quién tiene esta IP?») que reciben todos los equipos del segmento. NDP hace lo mismo con mensajes de ICMPv6 enviados a un grupo multicast derivado de la dirección buscada, así que casi nadie más tiene que atenderlos.

NDP hace además cosas que ARP no hace. Los routers anuncian por él el prefijo de la red para que los equipos se configuren solos, y antes de usar una dirección se comprueba que no la tenga ya otro.

## No bloquees ICMP a bulto

«Cerrar el ping» suele acabar en una regla que tira todo ICMP. En IPv4 ya molesta, porque por ICMP viajan los avisos de destino inalcanzable y el de «este paquete no cabe», sin el cual hay [conexiones que se quedan colgadas](mtu_mss_values.md). En IPv6 es peor: si tiras ICMPv6 te cargas NDP y tus máquinas dejan de encontrarse. La [RFC 4890](https://www.rfc-editor.org/rfc/rfc4890) detalla qué tipos no deberían filtrarse nunca.

Si lo que quieres es limitar los ping, limita solo eso, el *echo request*.

## Ping y traceroute, con matices

Un ping sin respuesta no demuestra que la máquina esté apagada, solo que no contesta a ese tipo de mensaje. Y el `traceroute` de Linux usa UDP por defecto; si quieres que sondee con ICMP, como `tracert` en Windows, pídeselo:

```bash
sudo traceroute -I 192.0.2.10
```

Cuando los dos métodos dan caminos distintos, normalmente hay un filtro que trata UDP e ICMP de forma diferente.

Los comandos de aquí no están probados en una máquina. Cambia `eth0` y las direcciones por las tuyas.

## Para seguir

Si lo que no entiendes son las direcciones `fe80::` que salen en la tabla, empieza por [direccionamiento IPv6](ipv6_addressing.md). Los tipos y códigos de ICMP, los filtros de Wireshark y la comparativa de ARP y NDP están en la [página completa de ICMP, ARP y NDP](https://docs.frikiteam.es/doc/networking/protocolos_icmp_arp_ndp/).
