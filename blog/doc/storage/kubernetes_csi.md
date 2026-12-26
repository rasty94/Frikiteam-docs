---
title: "Volúmenes en Kubernetes: Rook, Longhorn u OpenEBS según quién replica los datos"
description: "Antes de instalar un driver CSI, mira si tu aplicación ya replica, si necesitas RWX y si hay un Ceph o una cabina en la casa. Con eso la elección casi se hace sola."
updated: 2026-12-26
---

Un pod cae, Kubernetes lo levanta en otro nodo y la base de datos arranca vacía, o no arranca porque su disco se quedó en la máquina anterior. Para que el volumen siga al pod hace falta un almacenamiento detrás de un driver CSI, y al buscar cuál aparecen tablas de veinte filas que comparan Rook, Longhorn y OpenEBS.

Yo empezaría por otras preguntas, porque descartan opciones antes de mirar ningún benchmark.

## ¿Ya tienes almacenamiento?

Si hay una cabina o un Ceph funcionando fuera del clúster, úsalo con su driver: el del fabricante o `ceph-csi`. Montar otra capa de replicación encima de una cabina es pagar dos veces por lo mismo.

## ¿La aplicación ya replica?

Un PostgreSQL con réplicas, Kafka o Elasticsearch ya guardan varias copias. Ahí encaja un volumen **local** sin replicación, como [OpenEBS LocalPV LVM](https://github.com/openebs/lvm-localpv): la latencia de tu disco y ninguna red en medio. El precio es claro: si el nodo muere, ese volumen se va con él y es la aplicación la que se recupera desde otra réplica.

Con volúmenes locales, la StorageClass necesita `WaitForFirstConsumer`. Sin eso el volumen puede crearse en un nodo y el pod acabar en otro, y se queda en `Pending`:

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: openebs-lvm-local
provisioner: local.csi.openebs.io
parameters:
  storage: "lvm"
  volgroup: vg-data
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
```

No está probado en un clúster; sigue la documentación del driver. El grupo de volúmenes `vg-data` tiene que existir en cada nodo.

## Si no replica, replica el almacenamiento

Para una aplicación que no sabe de copias, necesitas que el volumen exista en varios nodos.

**Longhorn** es lo que pondría en un clúster pequeño: se instala con Helm, tiene interfaz y copias a S3 o NFS integradas. Pide `open-iscsi` en todos los nodos.

**Rook con Ceph** tiene sentido si además necesitas sistema de ficheros compartido de verdad u objetos S3, o el clúster va a ser grande. Te quedas con un Ceph que alguien tiene que saber operar, con sus [umbrales de capacidad](ceph/ceph_tuning.md) y sus avisos.

**OpenEBS Mayastor** apunta a latencia baja con NVMe y red rápida, y exige hugepages en los nodos. Sin ese requisito claro, no lo elegiría.

El caso de RWX, varios nodos escribiendo a la vez, estrecha más la lista: CephFS lo da de forma nativa y Longhorn a través de NFS. Y ojo con el nombre de `ReadWriteOnce`: significa un nodo, no un pod. Si quieres un solo pod, existe `ReadWriteOncePod`.

## Lo que ninguno resuelve solo

El snapshot del volumen vive en el mismo almacenamiento que el volumen. Necesitas una copia fuera, por ejemplo con [Velero moviendo los datos a un bucket](../backups/kubernetes_backup.md). Si vas por ahí con LocalPV LVM, mira antes la letra pequeña: el driver no restaura desde snapshot en volúmenes thick.

La caída de un nodo también hay que ensayarla. Kubernetes no sabe si la máquina está muerta o solo incomunicada, y el volumen puede quedarse enganchado. No fuerces el borrado de pods sin confirmar que el nodo está apagado, o dos procesos pueden acabar escribiendo en el mismo disco.

## Mi regla corta

Lo que ya exista, primero. Si la aplicación replica, volumen local. Si no, Longhorn salvo que necesites algo que solo Ceph te da. Después mide con `fio` dentro de un pod sobre el volumen que vayas a usar; las cifras de otros son de otro hardware.

## Para seguir

- [Storage en Kubernetes: la comparativa completa](https://docs.frikiteam.es/doc/storage/kubernetes_csi/), con StorageClasses, snapshots y diagnóstico
- [Backup de Kubernetes con Velero y etcd](../backups/kubernetes_backup.md)
