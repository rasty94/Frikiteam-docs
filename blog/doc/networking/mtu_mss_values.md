---
title: "Conecta, pero se queda colgado: encuentra la MTU que te está cortando"
description: "El ping responde, SSH abre sesión y la transferencia grande no avanza. Cómo medir la MTU real de un camino y arreglarlo recortando el MSS de TCP."
updated: 2026-12-26
---

Montas una VPN, o estrenas un router detrás de una conexión PPPoE, y todo parece bien. El ping responde y SSH abre la sesión. Luego haces un `cat` de un fichero largo o copias algo de un giga y ahí se queda, sin error y sin avanzar.

Cuando lo pequeño pasa y lo grande no, sospecha de la MTU: el tamaño máximo de paquete que admite un enlace. En Ethernet son 1500 bytes. PPPoE se queda 8 para sus cabeceras y deja 1492, y un túnel IPsec suele bajar a algo entre 1380 y 1420.

Que un salto intermedio tenga menos sitio no debería romper nada. El router que no puede reenviar el paquete avisa al emisor por ICMP y este manda paquetes más pequeños. El problema llega cuando un firewall se come ese aviso: el emisor no se entera y sigue reenviando el mismo paquete demasiado grande.

## Mídelo antes de tocar nada

Pide a `ping` que envíe un paquete de un tamaño concreto y que prohíba fragmentarlo. El número de `-s` son solo los datos, así que hay que restar 28 bytes a la MTU (20 de IP y 8 de ICMP):

```bash
ping -M do -s 1472 -c 3 192.0.2.10   # prueba una MTU de 1500
ping -M do -s 1464 -c 3 192.0.2.10   # prueba una MTU de 1492
```

Cambia `192.0.2.10` por la máquina del otro lado. Si el primero falla y el segundo pasa, ya tienes la cifra. Si no, sigue bajando hasta que responda y suma 28. Ten en cuenta que si el destino filtra ping fallarán todos, sea cual sea el tamaño.

`tracepath` hace la búsqueda por ti y además te dice en qué salto cambia:

```bash
tracepath example.com
```

## Recortar el MSS en el router

Podrías bajar la MTU en cada equipo de la red. Hay un atajo mejor para TCP, que es casi todo lo que se te va a atascar.

Al abrir una conexión, cada extremo anuncia su MSS: cuántos bytes de datos acepta en cada segmento. En IPv4 es la MTU menos 40; en IPv6, menos 60. Un router que está en medio puede reescribir ese anuncio para que los dos extremos manden segmentos que sí caben. En un router Linux:

```bash
sudo iptables -t mangle -A FORWARD -p tcp --tcp-flags SYN,RST SYN \
  -j TCPMSS --clamp-mss-to-pmtu
```

[`--clamp-mss-to-pmtu`](https://man7.org/linux/man-pages/man8/iptables-extensions.8.html) calcula el valor a partir de la MTU del camino, así que no tienes que escribir números. Su manual avisa de que con rutas asimétricas, con MTU distintas en cada sentido, puede no hacer lo que esperas. En ese caso fija la cifra con `--set-mss` (1452 para un PPPoE de 1492).

La regla se pierde al reiniciar, así que cuando veas que funciona guárdala con lo que use tu distribución. En un Cisco el equivalente es `ip tcp adjust-mss 1452` dentro de la interfaz. `ip tcp mss` se parece mucho, pero solo afecta a las conexiones del propio router.

Esto no ayuda a UDP. Si lo que falla va por UDP, baja la MTU de la interfaz del túnel o del equipo que envía:

```bash
sudo ip link set dev eth0 mtu 1420
```

Cambia la interfaz y la cifra por las tuyas. Ese ajuste también es temporal.

## Y los jumbo frames, qué

La tentación contraria es subir a 9000. Tiene sentido en una red de almacenamiento o de Ceph que controlas de punta a punta, porque basta un switch, un bridge o una VLAN en medio a 1500 para reproducir exactamente el síntoma de arriba. Se comprueba igual:

```bash
ping -M do -s 8972 -c 3 192.0.2.10
```

Para la red donde están tus clientes, deja 1500. Y si buscas rendimiento, mide antes y después con `iperf3`, porque las tarjetas actuales ya agrupan paquetes por hardware y la mejora puede ser menor de lo que esperas.

Los comandos de este artículo no están probados en una máquina; antes de aplicarlos en remoto, asegúrate de tener otra forma de entrar.

## Para seguir

Si el aviso ICMP te suena a chino, mira [qué hacen ICMP, ARP y NDP](protocolos_icmp_arp_ndp.md). Las tablas de MTU y MSS por tecnología y la configuración en Windows, Cisco y Juniper están en la [página completa de MTU y MSS](https://docs.frikiteam.es/doc/networking/mtu_mss_values/).
