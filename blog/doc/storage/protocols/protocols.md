---
title: "iSCSI, NFS, SMB, RBD o S3: cómo elegir sin mirar solo los gigas"
description: "Qué protocolo de almacenamiento encaja con cada carga y cómo medirlo con fio antes de decidir, sin fiarte de las medias."
updated: 2026-12-26
---

El volumen tiene espacio de sobra y el precio por tera cuadraba. Entonces llega la base de datos, cada escritura tarda más de la cuenta y las copias de la noche llenan el enlace. La capacidad era el dato fácil de comparar y el que menos decía.

Antes de elegir protocolo hay que saber dos cosas: qué espera tu aplicación encontrar al otro lado y qué número te va a doler primero.

## Bloque, ficheros u objetos

Con **iSCSI** y con **RBD**, el bloque nativo de Ceph, la máquina recibe un disco. Ella pone el sistema de ficheros y controla las colas. Es lo que elegiría para máquinas virtuales y bases de datos. iSCSI encaja si ya tienes una cabina, a la que conviene llegar por dos caminos (multipath). RBD, si ya tienes un clúster Ceph; montar uno solo para esto es mucho trabajo.

Con **NFS** y **SMB** recibes ficheros compartidos que varias máquinas pueden abrir a la vez. Para aplicaciones Linux, o contenedores que necesitan escribir en el mismo volumen, NFS 4.1. Para escritorios Windows, perfiles de usuario o cualquier cosa que dependa de sus permisos (ACL), SMB, con la firma o el cifrado que pida tu política.

**S3** no es un disco. Se guardan y se leen objetos enteros por HTTP, y por eso va bien para copias de seguridad y datos sin estructura, y mal para algo que reescribe trozos pequeños de un fichero continuamente.

En Kubernetes el reparto es el mismo: [un volumen de bloque](../kubernetes_csi.md) para el pod que escribe solo, como una base de datos, y NFS o SMB cuando varios pods comparten.

## Tres números que no dicen lo mismo

Los IOPS cuentan operaciones por segundo. El throughput, los megas por segundo. La latencia, lo que tarda cada operación. Una copia de seguridad vive del throughput; una base de datos, de la latencia de muchas operaciones pequeñas.

De la latencia mira los percentiles. Una media cómoda puede esconder que una de cada cien peticiones (el p99) tarda muchísimo más, y esas son las que tu usuario nota.

## Medirlo antes de decidir

`fio` genera la carga que le describas. Ejecútalo desde un cliente, sobre el volumen montado, que es donde va a vivir la aplicación. Este perfil mezcla lecturas y escrituras aleatorias de 4 KB:

```bash
cd /mnt/volumen-de-pruebas
fio --name=randrw --ioengine=libaio --direct=1 --rw=randrw --bs=4k --size=1G \
  --numjobs=4 --runtime=60 --time_based --iodepth=32 --group_reporting
```

Y este, lectura secuencial en bloques de 1 MB, para saber cuánto caudal hay:

```bash
fio --name=seqread --ioengine=libaio --direct=1 --rw=read --bs=1M --size=10G \
  --numjobs=1 --runtime=60 --time_based --group_reporting
```

> Ejecútalos así, sobre una carpeta vacía. Si apuntas `--filename` a un dispositivo de bloque y la prueba escribe, borras lo que hubiera en él.

El primero mantiene 128 operaciones en vuelo (4 procesos por 32 de [`iodepth`](https://fio.readthedocs.io/en/latest/fio_doc.html)). Sirve para ver hasta dónde llega el sistema, pero la latencia que sale es la de un sistema apretado. Si quieres saber cuánto tarda una operación suelta, repítelo con `--numjobs=1 --iodepth=1`. La distancia entre las dos medidas te dice mucho sobre cómo se comportará cuando se junten los clientes.

## Lo que falsea la prueba

Un solo cliente no representa a diez. Lanza la prueba desde varios a la vez si en producción va a haber varios. Mira también la red mientras corre, con `iperf` por separado para conocer su techo: un NFS lento es a veces un enlace saturado o un MTU mal puesto. Y vigila la CPU del cliente y del servidor, porque también puede ser el cuello de botella.

Cuando tengas los números, deja margen. Un 30 % por encima de tu pico de IOPS y de caudal es un punto de partida razonable, no una ley. Si varias cargas comparten cabina o clúster, un límite de QoS evita que la copia nocturna se coma a la base de datos.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

Los perfiles de `fio` comentados uno a uno están en [el ejemplo de fio](examples/fio_example.md). El detalle de versiones de NFS, el fichero de trabajo y el ajuste en Kubernetes, en la [página completa de la documentación](https://docs.frikiteam.es/doc/storage/protocols/protocols/).
