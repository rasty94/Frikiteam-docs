---
title: "iperf3: medir de verdad la red de casa"
description: "iperf3 en una red doméstica: TCP y UDP, sentido inverso y bidireccional, flujos paralelos, límites de Wi-Fi y CPU, cómo leer la salida, pruebas por VPN y cómo no dejar el servidor abierto."
keywords: "iperf3, ancho de banda, throughput, wifi, udp, jitter, retransmisiones, cpu, vpn, red doméstica"
tags: ['networking', 'performance', 'benchmarks']
updated: 2027-01-02
difficulty: beginner
estimated_time: 15 min
category: Redes
status: published
last_reviewed: 2026-12-27
prerequisites:
  - "Dos equipos en la misma red"
  - "Terminal y permisos para instalar paquetes"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# iperf3: medir de verdad la red de casa

## El problema

Copias un fichero grande al NAS y va a una fracción de lo que anuncia la caja del router. El culpable puede ser el disco, el protocolo de copia, el cable, el Wi-Fi o el propio NAS. `iperf3` quita de en medio casi todo eso: genera datos en memoria, los envía de un equipo a otro y cuenta cuántos llegan.

!!! note "Qué cubre y qué no"
    Aquí se trata el uso de `iperf3` en una red pequeña. La metodología completa para comparar resultados (con `ping`, `mtr`, `ethtool` y `ss`) está en [Comparativa de rendimiento](benchmarks.md), los overlays en [Medir Tailscale y NetBird](tailscale_netbird_performance.md) y los tamaños de paquete en [MTU y MSS](mtu_mss_values.md).

## 📋 Tabla de Contenidos

- [Instalación y primera prueba](#instalacion-y-primera-prueba)
- [Las dos direcciones](#las-dos-direcciones)
- [Flujos paralelos](#flujos-paralelos)
- [UDP: pérdida y jitter](#udp-perdida-y-jitter)
- [Cómo leer la salida](#como-leer-la-salida)
- [Por qué el Wi-Fi engaña](#por-que-el-wi-fi-engana)
- [Cuando el límite es la CPU](#cuando-el-limite-es-la-cpu)
- [A través de una VPN](#a-traves-de-una-vpn)
- [No dejes el servidor abierto](#no-dejes-el-servidor-abierto)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Instalación y primera prueba

```bash
sudo apt install iperf3     # Debian y Ubuntu
sudo dnf install iperf3     # Fedora, RHEL y derivadas
brew install iperf3         # macOS con Homebrew
```

El paquete de Debian pregunta si quieres arrancarlo como servicio. La respuesta por defecto es que no, y es la buena.

En un extremo arranca el servidor y en el otro el cliente:

```bash
# En el servidor (IP de ejemplo: 192.168.1.10)
iperf3 -s

# En el cliente
iperf3 -c 192.168.1.10
```

La prueba dura 10 segundos, usa TCP y el puerto 5201. Con `-t` cambias la duración, con `-p` el puerto (en los dos lados) y con `-O 3` descartas los primeros tres segundos, en los que TCP todavía está acelerando.

Elige bien el servidor: un equipo conectado **por cable** al router o al switch. Si los dos extremos van por Wi-Fi, mides dos enlaces de radio a la vez y no sabrás cuál es el lento.

## Las dos direcciones

Por defecto envía el cliente y recibe el servidor, así que mides la subida del cliente. La bajada se mide con `-R`, sin mover el servidor de sitio:

```bash
iperf3 -c 192.168.1.10          # cliente -> servidor
iperf3 -c 192.168.1.10 -R       # servidor -> cliente
iperf3 -c 192.168.1.10 --bidir  # las dos a la vez
```

No des por hecho que las dos cifras coinciden. En Wi-Fi, con potencias de emisión y antenas distintas en cada lado, la asimetría es habitual.

`--bidir` responde a otra pregunta: qué pasa cuando hay tráfico en ambos sentidos a la vez, como una copia de seguridad subiendo mientras alguien ve vídeo. En un enlace que no es full-duplex, cada sentido le quita tiempo al otro. Solo existe en versiones recientes; si `iperf3 --help` no la lista, actualiza.

## Flujos paralelos

`-P` abre varias conexiones de datos a la vez:

```bash
iperf3 -c 192.168.1.10 -P 4
```

La cifra que importa es la línea `[SUM]`. Si con cuatro flujos obtienes bastante más que con uno, el enlace no estaba lleno: un solo flujo TCP se quedaba corto por pérdidas, por tamaño de ventana o porque saturaba un núcleo de CPU. Si el total no cambia, ya estabas en el techo.

Las dos cifras son reales. Un flujo se parece a copiar un fichero; varios, a muchos usuarios o a un programa que descarga por trozos.

## UDP: pérdida y jitter

TCP reenvía lo que se pierde y ajusta su ritmo. UDP no: envía al ritmo que le pidas y el receptor cuenta lo que ha llegado.

```bash
iperf3 -c 192.168.1.10 -u -b 50M
iperf3 -c 192.168.1.10 -u -b 50M -R
```

!!! warning "Sin `-b`, UDP va a 1 Mbit/s"
    Es el valor por defecto. Una prueba UDP sin `-b` que da 1 Mbit/s no dice nada de tu red.

Con UDP la pregunta útil no es «cuánto cabe» sino «¿aguanta este caudal sin perder?». Pon en `-b` el caudal que necesita tu aplicación y mira pérdida y jitter. Para buscar el límite, sube `-b` por pasos hasta que la pérdida se dispare. `-b 0` quita el límite y puede dejar sin servicio al resto de la red mientras dura la prueba.

Si combinas `-b` con `-P`, el límite se aplica a cada flujo: `-b 50M -P 4` son 200 Mbit/s.

La conexión de control sigue siendo TCP, así que el firewall del servidor tiene que permitir el puerto 5201 en TCP y en UDP.

## Cómo leer la salida

Cada línea es un intervalo (un segundo por defecto, se cambia con `-i`). Al final aparece el resumen, con una línea marcada `sender` y otra `receiver`.

| Columna | Qué es |
|---|---|
| `Interval` | Tramo de la prueba, en segundos |
| `Transfer` | Datos movidos en ese tramo, en bytes (MBytes, GBytes) |
| `Bitrate` | Caudal, en bits por segundo (Mbits/sec, Gbits/sec) |
| `Retr` | TCP: segmentos retransmitidos por el emisor. Depende de su sistema operativo |
| `Cwnd` | TCP: ventana de congestión del emisor en ese intervalo |
| `Jitter` | UDP: variación del tiempo de llegada |
| `Lost/Total Datagrams` | UDP: datagramas perdidos sobre enviados |

**Bytes y bits no son lo mismo.** `Transfer` va en bytes y `Bitrate` en bits. Para comparar con lo que muestra tu explorador de ficheros en MB/s, divide los Mbit/s entre 8. Con `-f M` iperf3 da el caudal en MBytes/s.

**Quédate con la línea `receiver`.** Es lo que ha llegado al otro lado. La de `sender` puede incluir datos que se quedaron en los búferes.

**`Retr` alto y `Cwnd` que sube y baja** indican pérdidas en el camino. Unas pocas retransmisiones son normales, porque TCP busca el límite provocándolas. Lo sospechoso es que sean constantes en un enlace cableado que no está lleno.

Para guardar resultados o procesarlos, `-J` saca JSON:

```bash
iperf3 -c 192.168.1.10 -t 30 -J > cable-subida.json
iperf3 -c 192.168.1.10 --get-server-output   # añade lo que vio el servidor
```

## Por qué el Wi-Fi engaña

La velocidad que ves en las propiedades de la conexión es la **velocidad de enlace**: el ritmo de modulación negociado con el punto de acceso en ese instante. No es el caudal de tus datos, que queda bastante por debajo.

Hay varias razones. El aire es un medio compartido en el que solo transmite uno a la vez por canal, incluidos los vecinos. Cada envío lleva cabeceras, esperas y confirmaciones. Y la modulación cambia sola según la señal, así que dos pasos pueden mover el resultado.

```bash
iw dev wlan0 link    # Linux: señal y bitrate negociado (cambia wlan0 por tu interfaz)
```

Para medirlo con algo de criterio:

1. Servidor por cable, cliente por Wi-Fi.
2. Mide junto al punto de acceso y luego donde de verdad usas el equipo.
3. Prueba con y sin `-R`.
4. Repite varias veces, a horas distintas, con pruebas de 30 segundos.

Si el cliente llega al punto de acceso a través de un repetidor o de una malla sin cable de retorno, ese salto por radio también cuenta.

## Cuando el límite es la CPU

En enlaces rápidos, o con equipos modestos (un NAS antiguo, una placa ARM, un router), puede que no estés midiendo la red sino el procesador. `-V` añade al resumen el uso de CPU de los dos extremos:

```bash
iperf3 -c 192.168.1.10 -V
```

En paralelo, mira el uso **por núcleo** con `htop` o `mpstat -P ALL 1`. Un núcleo al 100 % con el resto parados es la señal.

La versión importa. Desde la 3.16, iperf3 usa un hilo por flujo, de modo que `-P 4` puede repartirse entre cuatro núcleos. Las anteriores son de un solo hilo: en ellas los flujos paralelos comparten núcleo y la alternativa es lanzar varios pares de cliente y servidor en puertos distintos. Comprueba la tuya con `iperf3 --version` en ambos extremos; Debian 12, por ejemplo, trae la 3.12.

!!! tip "No midas contra el router"
    Si ejecutas `iperf3` dentro del router, generar y recibir el tráfico lo hace su CPU, que no es el camino que siguen los paquetes que solo lo atraviesan. Para medir la red que pasa por él, pon cliente y servidor a ambos lados.

`-Z` usa envío *zero copy* y reduce el trabajo de CPU en el emisor.

## A través de una VPN

Se usa igual, apuntando a la IP del servidor **dentro** de la VPN:

```bash
iperf3 -s -B 100.64.0.10          # servidor: escucha solo en la IP de la VPN
iperf3 -c 100.64.0.10 -t 30       # cliente
iperf3 -c 100.64.0.10 -t 30 -R
```

Mide también el camino sin VPN entre los mismos equipos, si existe. Una cifra suelta no dice cuánto cuesta el túnel.

Tres cosas que cambian el resultado:

- **El cifrado consume CPU.** Vigila los dos extremos como en la sección anterior.
- **El camino puede no ser el que crees.** En una VPN mesh el tráfico puede ir directo o por un relay. Cómo comprobarlo está en [Medir Tailscale y NetBird](tailscale_netbird_performance.md).
- **La MTU es menor.** Si los pings pasan pero las transferencias se atascan, revisa [MTU y MSS](mtu_mss_values.md). `-M` fija el MSS de TCP para hacer la prueba.

Desde fuera de casa, el techo suele ser la subida de tu conexión: para quien descarga de tu red, mide con `-R`.

## No dejes el servidor abierto

Un `iperf3 -s` olvidado permite a cualquiera que llegue al puerto llenar tu enlace. No lo publiques en internet ni redirijas el puerto 5201 en el router.

Para una prueba puntual:

```bash
# Atiende una sola prueba y termina; si no llega nadie en 5 minutos, también
iperf3 -s -1 --idle-timeout 300 -B 192.168.1.10
```

`-B` ata el servidor a una IP concreta. Sin él escucha en todas, incluida cualquier interfaz pública que tenga el equipo.

Si el servidor tiene que quedarse encendido, limita además quién llega (firewall) y cuánto puede pedir:

```bash
iperf3 -s -B 192.168.1.10 --server-max-duration 60 --server-bitrate-limit 1G
```

`--server-max-duration` solo existe desde iperf3 3.20: en versiones anteriores el servidor no arranca con esa opción, así que quítala.

iperf3 también admite autenticación con usuario y contraseña, si se compiló con OpenSSL. El servidor necesita una clave RSA sin contraseña y un fichero de usuarios; el cliente, la clave pública:

```bash
openssl genrsa -out privada.pem 2048
openssl rsa -in privada.pem -outform PEM -pubout -out publica.pem
printf '%s' '{ana}cambia-esto' | sha256sum    # hash para usuario ana
echo "ana,EL_HASH" > usuarios.csv

iperf3 -s --rsa-private-key-path privada.pem --authorized-users-path usuarios.csv
iperf3 -c 192.168.1.10 --username ana --rsa-public-key-path publica.pem
```

La autenticación controla quién puede lanzar pruebas. Los datos de la prueba no van cifrados por ello.

## Troubleshooting

| Síntoma | Causa probable | Qué hacer |
|---|---|---|
| `Connection refused` | No hay servidor escuchando en esa IP o puerto | Revisa `-s`, `-p` y `-B` |
| La conexión caduca | Un firewall descarta el puerto | Abre 5201 TCP (y UDP) solo para tu red |
| `the server is busy running a test` | El servidor atiende una prueba cada vez | Espera, o levanta otro en otro puerto |
| UDP da 1 Mbit/s | Falta `-b` | Indica el caudal |
| TCP funciona y UDP no recibe nada | El firewall solo permite TCP | Abre también UDP |
| `--bidir` no se reconoce | Versión antigua | Actualiza en los dos extremos |
| Cae a casi cero tras el primer segundo | MTU o *offloads* de la tarjeta | Revisa [MTU y MSS](mtu_mss_values.md) y la [FAQ de iperf3](https://software.es.net/iperf/faq.html) |
| iperf3 va bien y copiar ficheros no | El límite es el disco o el protocolo | Ver [Troubleshooting de red](troubleshooting.md) y mide el disco |

## Buenas prácticas

- **Cambia una sola cosa entre pruebas.** Cable, sitio, canal o versión, no todo a la vez.
- **Misma versión en los dos extremos** cuando vayas a comparar.
- **Apunta las condiciones**: quién era servidor, sentido, flujos, cable o Wi-Fi.
- **Repite** y quédate con el valor típico, no con el mejor.
- **Cierra el servidor** al terminar.

## Referencias

- [Página oficial de iperf3](https://software.es.net/iperf/)
- [Opciones de línea de comandos](https://software.es.net/iperf/invoking.html)
- [FAQ de iperf3](https://software.es.net/iperf/faq.html)
- [Comparativa de rendimiento](benchmarks.md) · [MTU y MSS](mtu_mss_values.md)
- [Medir Tailscale y NetBird](tailscale_netbird_performance.md) · [Troubleshooting de red](troubleshooting.md)
