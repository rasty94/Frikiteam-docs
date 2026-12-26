---
title: "La copia va lenta: averigua qué la frena antes de cambiar de cable"
description: "Con ethtool, iperf3 y mtr se separa el enlace, la CPU y la pérdida de paquetes. En ese orden."
updated: 2026-12-26
---

Copias un fichero grande entre dos máquinas y va mucho más lento de lo que promete el cable. La culpa puede ser del puerto, del disco, de la CPU, de un salto que pierde paquetes o del cifrado, y cambiar cosas al azar no suele descubrir cuál.

Se descarta por capas, de abajo arriba. Anota cada resultado, porque los vas a comparar entre sí.

## Primero, lo que negoció la tarjeta

En las dos máquinas:

```bash
ethtool eth0 | grep -E 'Speed|Duplex'
ip -s link show eth0
```

Cambia `eth0` por tu interfaz (`ip -br link` las lista). Un puerto de gigabit que negocia `100Mb/s` suele ser un cable o un puerto en mal estado, y mientras no lo arregles no tiene sentido medir nada más. En el segundo comando, los contadores de errores o descartes que suben señalan al mismo sitio.

## Después, la red sin el disco

`iperf3` envía datos de memoria a memoria, así que deja fuera discos y protocolos de copia. En un extremo:

```bash
iperf3 -s
```

Y en el otro, con la IP del primero:

```bash
iperf3 -c 192.0.2.10 -t 30          # un flujo
iperf3 -c 192.0.2.10 -t 30 -P 4     # cuatro flujos
iperf3 -c 192.0.2.10 -t 30 -R       # en sentido contrario
```

Si `iperf3` da lo que esperas y la copia no, deja la red en paz: mira el disco y la herramienta con la que copias.

Si un flujo rinde poco y cuatro suman mucho más, el enlace aguanta y lo que se queda corto es cada conexión, por la ventana TCP, la latencia o un núcleo que no da más. Ten en cuenta que desde [iperf 3.16](https://github.com/esnet/iperf/releases/tag/3.16) cada flujo usa su propio hilo, y con versiones anteriores todos comparten uno. Usa la misma versión en los dos extremos.

Para saber si es la CPU, deja `mpstat -P ALL 1` (paquete `sysstat`) abierto durante la prueba. La media engaña: basta un núcleo al 100 % con los demás parados.

## Si la red se queda corta, busca pérdidas

```bash
mtr -rwn -c 100 192.0.2.10
```

La lectura tiene una trampa conocida. Pérdida en un salto intermedio con 0 % en el destino casi siempre es un router que da poca prioridad a responder ICMP, y no le pasa nada a tu tráfico. Preocúpate cuando la pérdida empieza en un salto y se mantiene hasta el final.

Mientras corre `iperf3`, `ss -ti dst 192.0.2.10` enseña lo que ve el kernel dentro de la conexión. Muchas retransmisiones en un enlace que parecía sano apuntan a pérdida o a un búfer que se desborda por el camino.

Queda el caso raro: el ping va bien y las transferencias grandes se atascan. Eso huele a MTU, y se comprueba con un ping que prohíbe fragmentar:

```bash
ping -M do -s 1472 -c 3 192.0.2.10
```

1472 bytes de carga más 28 de cabeceras son los 1500 habituales. Si ese falla y uno más pequeño pasa, el camino tiene un MTU menor, algo normal dentro de túneles y VPN. Los números de cada caso están en [MTU y MSS](mtu_mss_values.md).

## Para que la cifra valga dentro de un mes

Repite cada prueba varias veces, sin copias de seguridad ni descargas en marcha, y cambia una sola cosa entre tanda y tanda. Si vas a medir una VPN, mide antes el mismo camino sin ella: su coste es la diferencia. Con el número guarda la versión del kernel y de `iperf3`, el MTU y cuántos flujos usaste.

Comandos sin ejecutar para este artículo; salen de la documentación de cada herramienta.

## Para seguir

- [Metodología completa y tabla de síntomas](https://docs.frikiteam.es/doc/networking/benchmarks/)
- [Comparar Tailscale y NetBird sin engañarte](tailscale_netbird_performance.md)
