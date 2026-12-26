---
title: "Cuánto aguanta tu router virtual: mídelo antes de ponerlo en producción"
description: "Un banco de pruebas con dos máquinas, iperf3 y ping, y una ficha para que los números de hoy sirvan dentro de seis meses."
updated: 2026-12-26
---

Has montado un router virtual, funciona, y alguien pregunta si aguantará la línea de la oficina y la VPN con la otra sede. Las cifras que encuentres por ahí son de otro hipervisor, otra CPU y otra configuración. La respuesta para el tuyo sale de una tarde de pruebas.

## El montaje

Necesitas dos máquinas, una a cada lado del router. El tráfico tiene que atravesarlo: si lanzas `iperf3` contra el propio router, mides lo bien que genera y recibe paquetes, que es otra cosa.

Antes de empezar, apaga o aparta lo que pueda competir por la CPU del hipervisor, y comprueba que la MTU es la misma en los dos extremos. Apunta todo lo que define el escenario:

```text
Router y versión:
Hipervisor:
vCPU / RAM:
Tipo de NIC virtual (virtio, vmxnet3, e1000...):
Cifrado (ninguno, IPsec, WireGuard...):
Fecha:
```

Parece burocracia hasta que actualizas y el rendimiento cambia, y no recuerdas con qué tarjeta mediste la otra vez.

## Las medidas

En la máquina del otro lado arranca el servidor:

```bash
iperf3 -s
```

Desde la primera, TCP con cuatro flujos durante medio minuto, en un sentido y en el otro:

```bash
iperf3 -c <ip_servidor> -P 4 -t 30
iperf3 -c <ip_servidor> -P 4 -t 30 -R
```

Repite cada uno tres veces. Si las tres no se parecen, no hagas la media todavía: algo está interfiriendo, a menudo otra máquina del mismo host.

Para pérdida y *jitter* se usa UDP, indicando el caudal. Sin `-b`, [iperf3 envía UDP a solo 1 Mbit/s](https://software.es.net/iperf/invoking.html) y todo parecerá perfecto.

```bash
iperf3 -c <ip_servidor> -u -b 300M -t 30
```

La latencia se mide con `ping`:

```bash
ping -c 100 <ip_servidor>
```

Hazlo en reposo y otra vez mientras `iperf3` satura el enlace. La segunda cifra es la que notarán en una videollamada. Para saber cuánto añade el router, compara con las dos máquinas en el mismo segmento, sin router por medio.

Mientras tanto, mira la CPU en el hipervisor. Un caudal que se queda corto con un núcleo al cien por cien ya te dice dónde está el techo.

Si el router va a hacer de VPN, repite todo a través del túnel y anótalo aparte. Mezclar cifras con y sin cifrado en la misma columna no sirve para decidir nada.

## Fija el aprobado antes de medir

Con los números delante, cualquier resultado parece suficiente. Escribe antes lo que necesitas. Para una pyme, un punto de partida razonable sería:

| Medida | Objetivo |
| --- | --- |
| Rendimiento sin cifrar | 1 Gbps o más |
| Rendimiento por VPN | 300 Mbps o más |
| Latencia añadida | 5 ms o menos |
| Pérdida | 0,5 % o menos |
| CPU media | por debajo del 80 % |

Son objetivos de ejemplo, no resultados de ningún producto. Parte de lo que contrata tu línea y de lo que la gente va a hacer con ella.

## Si tienes alta disponibilidad

Deja un `ping` continuo, apaga el router activo y cuenta cuánto tarda en volver el tráfico. Comprueba además si las sesiones abiertas, como una descarga o un SSH, sobreviven al salto. Hazlo tres veces y en un horario en el que un fallo no moleste a nadie.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

La [plantilla completa](https://docs.frikiteam.es/doc/networking/vrouter_benchmark_template/) trae la tabla para varias corridas, perfiles de objetivos para casa, pyme e ISP y un modelo de informe. Si todavía estás eligiendo, tienes el [repaso a los routers virtuales](vrouters.md).
