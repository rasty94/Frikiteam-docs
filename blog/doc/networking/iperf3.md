---
title: "Mide tu red de casa con iperf3 y descubre dónde se atasca"
description: "Cómo saber si la lentitud está en el cable, el Wi-Fi, la CPU o la VPN, con pocas pruebas de iperf3 y sin dejar un servidor abierto."
updated: 2026-12-27
---

Copias una película al NAS y la barra avanza a una fracción de lo que promete la caja del router. Antes de cambiar nada conviene saber si el problema está en la red o en otro sitio, porque una copia de ficheros mezcla disco, protocolo, procesador y enlace. `iperf3` envía datos generados en memoria de un equipo a otro y cuenta cuántos llegan, así que deja la red casi sola.

Necesitas dos equipos con él instalado (`apt`, `dnf` o `brew install iperf3`). Pon de servidor uno conectado por cable al router. Si los dos van por Wi-Fi medirás dos enlaces de radio a la vez y no sabrás cuál es el lento.

```bash
iperf3 -s                        # en el servidor
iperf3 -c 192.168.1.10           # en el cliente: subida
iperf3 -c 192.168.1.10 -R        # bajada
```

Por defecto envía el cliente; `-R` le da la vuelta sin mover el servidor. Mira las dos, porque en Wi-Fi es normal que no coincidan. Al final verás una línea `sender` y otra `receiver`: quédate con la segunda, que es lo que ha llegado. Y fíjate en las unidades. El caudal se da en bits por segundo y tu explorador de ficheros suele hablar en bytes, así que para comparar hay que dividir entre 8.

Con esa primera cifra, la siguiente prueba es abrir varios flujos:

```bash
iperf3 -c 192.168.1.10 -P 4
```

Si la línea `[SUM]` sube bastante respecto a un solo flujo, el enlace no estaba lleno. Una conexión TCP sola se quedaba corta, por pérdidas, por ventana o por un núcleo de CPU saturado. Si el total no cambia, ese es el techo.

## Si el sospechoso es el Wi-Fi

La velocidad que enseña el sistema en las propiedades de la conexión es la que se ha negociado con el punto de acceso, no la que van a tener tus datos. El aire se comparte, incluido el vecino que usa tu mismo canal, cada envío lleva sus confirmaciones y la modulación cambia según la señal. Haz la prueba pegado al punto de acceso y repítela donde usas el equipo de verdad. La diferencia entre las dos te dice cuánto pierdes por cobertura.

Para saber si el Wi-Fi corta o tartamudea, que es lo que se nota en una videollamada, sirve más una prueba UDP al caudal que necesitas:

```bash
iperf3 -c 192.168.1.10 -u -b 50M
```

Mira la pérdida y el jitter. No olvides `-b`: sin él, UDP envía a 1 Mbit/s y el resultado no dice nada.

## Si el sospechoso es el procesador

En un NAS viejo, una placa ARM o un enlace rápido, lo que estás midiendo puede ser la CPU. Añade `-V` para que el resumen incluya su uso en los dos extremos, y mira con `htop` si hay un núcleo al 100 % mientras los demás descansan. Las versiones anteriores a la 3.16 usan un solo hilo, de modo que en ellas `-P 4` no reparte el trabajo entre núcleos. Debian 12 trae la 3.12.

Tampoco pongas el servidor dentro del router. Generar el tráfico le cuesta CPU, y eso no es lo que hace cuando tus paquetes solo lo atraviesan.

## Por una VPN

Apunta a la IP que el servidor tiene dentro de la VPN y compara, si puedes, con la misma prueba sin túnel. La diferencia es lo que cuesta cifrar y encapsular, más el rodeo si el tráfico va por un relay en lugar de ir directo. Si el ping funciona pero las transferencias se quedan colgadas, sospecha de la [MTU](mtu_mss_values.md).

## Al terminar, cierra

Un `iperf3 -s` olvidado deja que cualquiera que llegue al puerto 5201 te llene el enlace. No lo redirijas nunca desde el router. Para una prueba suelta, deja que se cierre solo:

```bash
iperf3 -s -1 --idle-timeout 300 -B 192.168.1.10
```

Atiende una prueba y termina, se rinde a los 5 minutos si no llega nadie y solo escucha en la IP que le indicas. Apunta junto a cada resultado quién hacía de servidor, el sentido y si ibas por cable o por aire; una cifra sin eso no sirve para comparar dentro de un mes.

## Para seguir

- La [página completa de iperf3](https://docs.frikiteam.es/doc/networking/iperf3/) tiene autenticación, límites del servidor y la tabla de fallos.
- Para un método con latencia y pérdidas, la [comparativa de rendimiento](benchmarks.md).
