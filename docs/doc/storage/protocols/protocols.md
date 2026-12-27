---
title: "Protocolos y Métricas de Almacenamiento"
tags: ['storage', 'performance', 'benchmarks']
description: Resumen de protocolos (iSCSI, NFS, SMB, Ceph RBD, S3), métricas clave (IOPS, latencia, throughput), y buenas prácticas de medición.
keywords: iops, latencia, throughput, iSCSI, NFS, SMB, rbd, s3, storage protocols, métricas
updated: 2026-12-27
difficulty: advanced
estimated_time: 14 min
category: Almacenamiento
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conocimientos básicos de DevOps"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Protocolos y Métricas de Almacenamiento

Elegir almacenamiento mirando solo los gigabytes libres acaba mal en cuanto una base de datos dispara la latencia de escritura o un backup satura el enlace. Antes de decidir entre iSCSI, NFS, SMB, RBD o S3 conviene entender qué protocolo encaja con cada carga y qué métricas —IOPS, latencia y throughput— importan de verdad al dimensionar y operar discos.

## Protocolos comunes

- **iSCSI**: Bloque sobre IP, uso típico en entornos VM y bases de datos.
- **NFS**: Sistema de archivos en red, usado por aplicaciones que necesitan compartir ficheros.
- **SMB/CIFS**: Protocolos de archivos orientados a entornos Windows y archivos compartidos.
- **RBD (Ceph RADOS Block Device)**: Bloque distribuido nativo de Ceph.
- **S3 / Object Storage**: Interfaz de objetos, adecuada para backups, datos no estructurados y lakes.

## Métricas clave

- **IOPS** (operaciones por segundo): mide la cantidad de operaciones de E/S.
- **Latencia** (ms): tiempo medio de respuesta por operación (p99, p95).
- **Throughput** (MB/s): ancho de banda efectivo para operaciones secuenciales.
- **Queue depth**: profundidad de colas en hosts y controladoras.
- **Utilización**: uso de CPU/Red/Disco en nodos de almacenamiento.

## Buenas prácticas de medición

- Establecer picos y patrones: medir tanto cargas sostenidas como picos.
- Usar herramientas: `fio` para bloque, `rclone`/`s3bench` para object, `iperf` para red.
- Medir percentiles de latencia (p50/p95/p99) no sólo medias.
- Correlacionar con métricas de red y CPU para identificar cuellos de botella.

## Recomendaciones operativas

- Reservar headroom para picos (ej. +30% IOPS/throughput).
- Evitar sobreaproporcionamiento en capas críticas.
- Usar QoS/limits cuando sea necesario para aislar cargas.

## Profundización en NFS: versiones y pNFS

- **NFSv3**: muy extendido, diseño esencialmente stateless (locks se manejan via lockd), sencillo pero limitado en features como delegations y sesiones.

- **NFSv4 (4.0 / 4.1 / 4.2)**: NFSv4 unifica autenticación, locking y estado en el propio protocolo. Las versiones posteriores añaden:

  - **NFSv4.1**: introduce sesiones y, entre otras extensiones, implementa pNFS (Parallel NFS) que permite acceder a datos en paralelo directamente en los data servers usando distintos layouts (file, block, object).

  - **NFSv4.2**: añade operaciones avanzadas como server-side copy, sparse files, y mejoras en atributos y performance.

> pNFS (Parallel NFS): permite escalar I/O repartiendo datos en múltiples servidores de datos. Requiere soporte en cliente, metadata server y data servers; existen layouts de tipo **FILE**, **BLOCK** y **OBJECT**. Es útil para cargas con alto paralelismo (HPC, grandes clústeres de datos).

## `fio` — ejemplos prácticos

Ejecuta `fio` contra un punto de montaje NFS o un dispositivo de bloque para medir comportamiento. Ejemplos comunes:

!!! danger "Las pruebas de escritura destruyen datos"
    Sin `--filename`, estos ejemplos crean ficheros en el directorio actual. Si apuntas `--filename` a un dispositivo de bloque, las pruebas de escritura borran lo que haya en él.

1) Random mixed read/write (4k):

```bash
fio --name=randrw --ioengine=libaio --direct=1 --rw=randrw --bs=4k --size=1G \
  --numjobs=4 --runtime=60 --time_based --iodepth=32 --group_reporting \
  --output-format=json --output=randrw.json
```

1) Sequential read (1M) — medir throughput:

```bash
fio --name=seqread --ioengine=libaio --direct=1 --rw=read --bs=1M --size=10G \
  --numjobs=1 --runtime=60 --time_based --group_reporting --output-format=json
```

1) Random write stress (4k):

```bash
fio --name=randwrite --ioengine=libaio --direct=1 --rw=randwrite --bs=4k --size=2G \
  --numjobs=8 --runtime=120 --time_based --iodepth=64 --group_reporting --output-format=json
```

1) Ejemplo de job file (`fio_job.ini`):

```ini
[global]
ioengine=libaio
direct=1
time_based
runtime=60
group_reporting
size=1G

[randread]
bs=4k
rw=randread
iodepth=32
numjobs=4

[randwrite]
bs=4k
rw=randwrite
iodepth=32
numjobs=4
```

Interpretación básica de resultados:

- **IOPS** y **BW** (bandwidth) informan sobre capacidad.
- **lat (latency)** en percentiles (p50/p95/p99) muestra estabilidad y picos.
- Correlacionar iodepth/numjobs para entender si el sistema es CPU/IO/Network bound.

Recomendaciones para pruebas en NFS

- Ajustar `rsize`/`wsize` en el montaje si es necesario. `noatime` y `nodiratime` [no tienen efecto en montajes NFS](https://man7.org/linux/man-pages/man5/nfs.5.html).
- Realizar pruebas desde varios clientes para simular concurrencia real.
- Asegurarse de que la red (MTU, switch buffers) no se convierta en cuello de botella.

## Diagnóstico por protocolo

`fio` dice cuánto rinde un volumen; para saber por qué va mal, mira cada capa desde el cliente mientras la carga está en marcha. Antes que nada, comprueba la red: con MTU 9000, `ping -M do -s 8972 <ip_cabina>` ([`ping`](https://man7.org/linux/man-pages/man8/ping.8.html)) debe responder; si falla y un ping normal no, algún salto no admite jumbo frames. Los contadores de errores y descartes de [`ethtool -S <interfaz>`](https://man7.org/linux/man-pages/man8/ethtool.8.html) que crecen apuntan al enlace, y [`ss -tin`](https://man7.org/linux/man-pages/man8/ss.8.html) muestra retransmisiones TCP por conexión.

En bloque (iSCSI, NVMe-oF, RBD), usa [`iostat -x 5`](https://man7.org/linux/man-pages/man1/iostat.1.html): `r_await` y `w_await` son la latencia en ms incluyendo la cola, y `aqu-sz` la cola media. Latencia y cola que suben juntas sin que suban las IOPS indican saturación. No te fíes de `%util` en cabinas ni SSD, que atienden peticiones en paralelo.

### iSCSI

```bash
iscsiadm -m session -P 3    # estado de cada sesión, portal, parámetros y discos asociados
multipath -ll               # rutas por LUN y su estado
dmesg -T | grep -iE 'iscsi|connection|multipath'
```

- Menos sesiones de las esperadas: falta el login a algún portal ([README de open-iscsi](https://github.com/open-iscsi/open-iscsi/blob/master/README)).
- Rutas `faulty`: inservibles; revisa cable, switch o controladora. `ghost` es una ruta en espera, normal en arrays activo/pasivo ([`multipathd`](https://github.com/opensvc/multipath-tools/blob/master/multipathd/multipathd.8.in)).
- E/S congelada y después errores: el NOP-Out expiró y corre `replacement_timeout`. Con multipath, un valor alto retrasa la conmutación.

### NFS

```bash
nfsstat -m               # versión, rsize/wsize, proto y opciones realmente negociadas
nfsiostat 5 /mnt/datos   # ops/s, retrans, RTT y tiempo total por lectura y escritura
nfsstat -c -r            # llamadas y retransmisiones RPC del cliente
```

En [`nfsiostat`](https://man7.org/linux/man-pages/man8/nfsiostat.8.html), `avg RTT` es el tiempo de red más servidor y `avg exe` añade la espera en el cliente:

- RTT alto: mira la red y el servidor.
- `exe` muy por encima de RTT: las peticiones hacen cola en el cliente antes de salir.
- `retrans` que crece: pérdidas de red o un servidor que no contesta a tiempo.
- `rsize`/`wsize` menores de lo que pediste: manda lo negociado ([`nfsstat -m`](https://man7.org/linux/man-pages/man8/nfsstat.8.html)).

### NVMe-oF (TCP)

```bash
modprobe nvme-tcp
nvme discover --transport=tcp --traddr=<ip> --trsvcid=8009   # subsistemas que anuncia el target
nvme connect --transport=tcp --traddr=<ip> --trsvcid=4420 --nqn=<nqn>
nvme list-subsys             # controladores (rutas) de cada subsistema y su estado
nvme smart-log /dev/nvme0    # avisos y errores de medio que declara el dispositivo
```

Los puertos 8009 (descubrimiento) y 4420 (E/S) son los habituales; usa los que publique tu cabina. Sintaxis: [`discover`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-discover.txt), [`connect`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-connect.txt), [`list-subsys`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-list-subsys.txt) y [`smart-log`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-smart-log.txt) (en la rama de desarrollo, alias de `nvme log smart`).

- Una ruta en `connecting` y no en `live`: el host está reintentando; comprueba red y target ([estados en el kernel](https://github.com/torvalds/linux/blob/master/drivers/nvme/host/sysfs.c)).
- Menos rutas de las esperadas: falta un `connect` por cada IP del target.

### RBD, SMB y S3

```bash
rbd perf image iostat <pool>   # IOPS, ancho de banda y latencia por imagen
ceph osd perf                  # latencia de commit y apply por OSD
cifsiostat 5                   # operaciones y bytes por recurso SMB montado
cat /proc/fs/cifs/Stats        # peticiones y fallos por tipo de operación
curl -s -o /dev/null -w 'tcp %{time_connect} tls %{time_appconnect} ttfb %{time_starttransfer} total %{time_total}\n' '<presigned_url>'
```

- RBD: una imagen que acapara IOPS es un vecino ruidoso ([`rbd`](https://docs.ceph.com/en/latest/man/8/rbd/)); un OSD con latencia muy superior al resto apunta a su disco o nodo ([`ceph`](https://docs.ceph.com/en/latest/man/8/ceph/)).
- SMB: fallos que crecen en [`Stats`](https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/cifs/usage.rst) piden mirar el log del servidor; para los campos, [`cifsiostat`](https://github.com/sysstat/sysstat/blob/master/man/cifsiostat.in).
- S3: los tiempos de [`curl`](https://curl.se/docs/manpage.html) son acumulados. Mucho tiempo entre TLS y `ttfb` es del servicio; entre `ttfb` y total, de la transferencia. Un `503 Slow Down` pide reducir o repartir las peticiones ([AWS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html)).

## Elección rápida: iSCSI vs NFS vs SMB
- **Bases de datos/VMs**: iSCSI/RBD (bloque) para latencia y control de colas; multipath y ALUA habilitados.
- **Compartido entre apps**: NFSv4.1 (pNFS si aplica) para workloads de ficheros o RWX en contenedores.
- **Usuarios/Ofimática**: SMB para escritorio y perfiles; habilitar firmas/cifrado según políticas.
- **Contenedores RWX**: NFS (CSI) o SMB CSI si la app requiere ACLs de Windows.
- **Contenedores RWO**: RBD/iSCSI CSI para bases de datos en Kubernetes.

## Restic/Borg con storage distribuido (Ceph/MinIO)
- **Repositorio**: S3 (Ceph RGW/MinIO) con versionado activado; usar buckets dedicados por entorno.
- **Concurrencia**: limitar `--limit-upload`/`--max-repack-size` para no saturar OSDs en recompactaciones.
- **Cifrado**: llaves gestionadas fuera del clúster; rotación periódica y pruebas de restore.
- **Retención**: políticas `keep-daily/weekly/monthly`; programar `restic forget --prune` fuera de horas pico.
- **Health**: pruebas de restore mensuales en un bucket aislado; validar latencia/throughput del backend.

## Optimización de storage para contenedores (Kubernetes + CSI)
- **StorageClasses**: definir por tier (`gold/silver/bronze`) con `reclaimPolicy` adecuada (`Retain` prod, `Delete` dev).
- **Binding**: `volumeBindingMode: WaitForFirstConsumer` para evitar scheduling en nodos sin conectividad a storage.
- **RWX**: NFS/SMB CSI o soluciones tipo RWX provisioner; validar `fsGroup` y permisos.
- **Snapshots/clones**: crear `VolumeSnapshotClass` y usar clones para pruebas rápidas.
- **Topología**: usar `allowedTopologies` y etiquetas de zona/rack para evitar montajes cross-rack innecesarios.

Ejemplo de StorageClass (bloque):

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gold-rbd
# Fragmento: faltan clusterID y las referencias a los Secrets de Rook
provisioner: rook-ceph.rbd.csi.ceph.com
parameters:
  pool: rbd-gold
  imageFeatures: layering,exclusive-lock,object-map,fast-diff,deep-flatten
allowVolumeExpansion: true
reclaimPolicy: Delete
volumeBindingMode: WaitForFirstConsumer
```

## Enlaces relacionados

- [Ejemplo fio](examples/fio_example.md) — cómo medir IOPS, latencia y ancho de banda sin engañarte, con los cuatro perfiles canónicos y los errores que invalidan una medición.
- [Kubernetes CSI](../kubernetes_csi.md) — estos mismos protocolos vistos desde el aprovisionamiento dinámico de volúmenes.

---

## Referencias

- [RFC 7530: NFSv4.0](https://www.rfc-editor.org/rfc/rfc7530)
- [RFC 8881: NFSv4.1](https://www.rfc-editor.org/rfc/rfc8881)
- [RFC 7143: iSCSI](https://www.rfc-editor.org/rfc/rfc7143)
- [fio: documentación](https://fio.readthedocs.io/en/latest/fio_doc.html)
