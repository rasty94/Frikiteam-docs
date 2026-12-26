---
title: "Tu servidor ya tiene IPv6: cómo leer sus direcciones y qué revisar"
description: "Qué son las fe80, las fd y las globales que salen en ip addr, y por qué con IPv6 conviene mirar el cortafuegos antes que ninguna otra cosa."
updated: 2026-12-26
---

Haces `ip addr` en un servidor para buscar su IPv4 y debajo aparecen dos o tres direcciones larguísimas que no has puesto tú. Lo habitual es ignorarlas. El problema es que alguna puede ser alcanzable desde internet aunque nunca hayas pensado en ella.

```bash
ip -6 addr show
```

## Leerlas

Son 128 bits escritos en ocho grupos hexadecimales, con dos atajos para que no sea insoportable: los ceros a la izquierda de cada grupo se quitan, y una racha de grupos a cero se sustituye por `::`, una sola vez por dirección.

```text
2001:0db8:85a3:0000:0000:8a2e:0370:7334
2001:db8:85a3::8a2e:370:7334
```

Con el principio de cada una ya sabes qué es. `::1` es la propia máquina. Las que empiezan por `fe80:` son de enlace local: se crean solas y solo sirven dentro del mismo segmento de red. Las que empiezan por `fd` son privadas, parecidas a una 192.168. Y las que empiezan por `2` o `3` son globales, enrutables en internet. Esas son las que importan hoy.

El `2001:db8::` de los ejemplos está [reservado para documentación](https://www.rfc-editor.org/rfc/rfc3849): no lo copies tal cual en un servidor.

A las de enlace local hay que decirles por qué interfaz salir, porque todas las interfaces comparten el mismo prefijo:

```bash
ping -6 fe80::1%eth0
```

## Por qué hay tantas

Una interfaz puede tener varias a la vez, y es normal. Los routers anuncian el prefijo de la red y cada equipo completa el resto de la dirección por su cuenta (se llama SLAAC). Los primeros 64 bits son la red y los últimos 64, el equipo. Algunos sistemas añaden además [direcciones temporales](https://www.rfc-editor.org/rfc/rfc8981) que van cambiando, para que no se te pueda seguir por la misma dirección.

Para un servidor quieres una fija, porque es la que irá en el DNS, en un registro AAAA.

```bash
ip addr add 2001:db8::10/64 dev eth0
ip -6 route add default via 2001:db8::1 dev eth0
```

Eso se pierde al reiniciar. Para que sea permanente, ponlo en la configuración de red de tu distribución. Muchos proveedores te dan en su panel el prefijo y la puerta de enlace; usa los suyos.

## Lo que hay que revisar

En IPv4, el NAT de casa esconde tus equipos aunque nadie lo haya diseñado como cortafuegos. Con IPv6 lo normal es que cada máquina tenga su dirección global, así que lo único que la separa de internet es un filtro. Mira qué está escuchando:

```bash
ss -tln
```

Todo lo que veas en `[::]` o en `*` acepta conexiones por IPv6. Después comprueba que tu cortafuegos tiene reglas para IPv6 y no solo para IPv4. En nftables, una tabla de la familia `inet` cubre las dos; una de la familia `ip`, solo IPv4.

Ojo también con Docker: publicar un puerto con `-p 80:80` lo abre en [todas las direcciones de la máquina](https://docs.docker.com/engine/network/port-publishing/), las IPv6 incluidas.

Y un error que rompe cosas: bloquear ICMPv6 entero, como se hacía con el ping. IPv6 lo usa para descubrir vecinos y routers y para ajustar el tamaño de los paquetes. El [RFC 4890](https://www.rfc-editor.org/rfc/rfc4890) detalla qué tipos se pueden filtrar y cuáles no.

## Qué haría yo

No desactivaría IPv6 solo porque incomoda. Escribiría las mismas reglas para los dos protocolos, probaría los puertos desde fuera por IPv6 y publicaría el registro AAAA al final, cuando lo anterior esté hecho. Si en tu red no tienes IPv6 ni lo vas a tener a corto plazo, basta con entender las `fe80` y no alarmarte al verlas.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

Los tipos de dirección, multicast y los mecanismos de transición están en la [página completa de la documentación](https://docs.frikiteam.es/doc/networking/ipv6_addressing/). Para entender cómo se encuentran los vecinos sin ARP, mira [ICMP, ARP y NDP](protocolos_icmp_arp_ndp.md).
