---
title: "Cuánto rinde tu disco de verdad: dos pruebas con fio y cómo leerlas"
description: "Por qué el número de dd engaña, un fichero de fio para medir base de datos y copias, y qué mirar en la salida antes de creértelo."
updated: 2026-12-26
---

Alguien pregunta cuánto rinde el disco de ese servidor y sale un `dd`:

```bash
dd if=/dev/zero of=/mnt/datos/test bs=1M count=1024
```

El resultado suele ser estupendo. También es casi inútil: sin más opciones, `dd` puede devolver el control cuando los datos todavía están en la memoria del sistema y no en el disco. Y aunque lo arregles con `oflag=direct`, estás midiendo una sola cosa, una escritura secuencial con una petición cada vez. Tu base de datos no trabaja así.

[fio](https://fio.readthedocs.io/en/latest/fio_doc.html) te deja describir la carga que te importa y medirla con estadísticas de latencia.

## Primero, no rompas nada

fio escribe de verdad. Si apuntas `filename=` a un dispositivo como `/dev/sdb`, destruyes lo que tenga. Usa un fichero dentro de un sistema de ficheros donde te sobre espacio y lee dos veces la ruta antes de pulsar Intro.

## El fichero de trabajo

Dos pruebas responden a las dos preguntas habituales: cómo irá una base de datos leyendo bloques pequeños salteados, y a qué velocidad puedo volcar una copia de seguridad. Guarda esto como `disco.fio`:

```ini
[global]
ioengine=libaio
direct=1
time_based=1
group_reporting=1
filename=/mnt/pruebas/fio.dat
size=16G

[randread-4k]
rw=randread
bs=4k
iodepth=32
numjobs=4
runtime=120
ramp_time=15

[seqwrite-1M]
rw=write
bs=1M
iodepth=16
runtime=60
ramp_time=10
```

Lánzalas por separado, porque juntas compiten por el mismo disco y ninguna mide lo que dice:

```bash
fio --section=randread-4k disco.fio
fio --section=seqwrite-1M disco.fio
```

Tres líneas sostienen todo lo demás. `direct=1` evita la caché del sistema; sin ella mides RAM. `libaio` permite tener varias peticiones en vuelo, pero en Linux solo funciona así con `direct=1`. E `iodepth` multiplicado por `numjobs` es la cola real: aquí, 128 peticiones a la vez en la primera prueba. Si comparas dos máquinas, esa cifra tiene que ser la misma en las dos.

`ramp_time` descarta los primeros segundos para que el arranque no ensucie la media.

## Qué mirar en la salida

Antes de las cifras, busca `err=` en la primera línea de cada prueba. Si no es 0, el resultado no vale aunque fio siga imprimiendo estadísticas.

Después, según la prueba. Con bloques de 4k importan las IOPS, las operaciones por segundo. Con bloques de 1M importa el ancho de banda. Y en las dos, los percentiles de `clat`, el tiempo que tarda cada petición en completarse.

El percentil 99 merece más atención que la media. Significa que una de cada cien operaciones tarda eso o más, y una página web que hace veinte lecturas para pintarse se va a encontrar con alguna de ellas a menudo. Si el p99 queda muy lejos del p50, algo se atasca a ratos: el recolector de basura del SSD, la red si el disco es remoto, otra carga en la máquina.

Si lo que te interesa es la latencia limpia del dispositivo, repite la lectura con `iodepth=1` y `numjobs=1`. Con una cola profunda estás midiendo también la espera que tú mismo has creado.

## Cuando el número es demasiado bueno

Desconfía de dos casos. El primero es un volumen recién creado con aprovisionamiento fino: los bloques que nunca se han escrito devuelven ceros sin tocar el disco, así que rellénalo con una escritura antes de medir lecturas. El segundo es el SSD con caché rápida: un minuto de escritura puede caber entero en ella. Para escritura aleatoria sostenida, que es la prueba dura, alarga `runtime` a cinco minutos.

Repite cada medición tres veces y apunta la dispersión. Guarda el fichero `disco.fio` junto a los resultados, con la versión de fio y del kernel. Dentro de seis meses querrás repetir exactamente la misma prueba, y es la única comparación que significa algo. Las cifras del fabricante están medidas con otra cola y otro método.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

Los cuatro perfiles completos, la salida en JSON y la comparación entre NFS e iSCSI están en la [página completa de la documentación](https://docs.frikiteam.es/doc/storage/protocols/examples/fio_example/). Si el disco llega por la red, repasa antes los [protocolos y métricas de almacenamiento](../protocols.md).
