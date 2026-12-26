---
title: "Backup de Kubernetes: lo que Git no te va a devolver"
description: "Snapshots de etcd para perder el clúster, Velero para perder un namespace, y los huecos por los que se cuela un backup que no sirve."
updated: 2026-12-26
---

Alguien lanza un `kubectl delete namespace` en el contexto equivocado. Piensas que no pasa nada, porque todo está en Git, y Argo CD o tus manifiestos lo levantan otra vez. Los Deployments vuelven. La base de datos vuelve también, vacía.

Git guarda cómo se construye el clúster. No guarda las tablas de PostgreSQL, los Secrets que creaste a mano ni lo que un operador generó por su cuenta. Y si cifras secretos con SOPS o Sealed Secrets, tampoco la clave que los descifra, que tiene que estar a salvo fuera del clúster.

Para eso hacen falta dos herramientas, porque hay dos desastres distintos: perder el clúster y perder una parte.

## Perder el clúster: snapshot de etcd

etcd guarda el estado de todos los objetos. En un clúster de kubeadm, desde un nodo de control:

```bash
etcdctl \
  --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /var/backups/etcd/etcd-$(date +%F).db
```

Basta con un nodo, y el fichero hay que sacarlo de ahí. Guarda también `/etc/kubernetes/pki`. En k3s con etcd embebido es `k3s etcd-snapshot save`, y necesitarás además el token del servidor. En k3s con un solo servidor y SQLite ese comando [no aplica](https://docs.k3s.io/datastore/backup-restore).

Ojo con lo que es esto: todo o nada. Restaurar un snapshot devuelve el clúster entero a ese instante, en todos los miembros a la vez. Para recuperar un namespace no sirve. Y lleva tus Secrets dentro, en claro si no has activado el cifrado en reposo.

## Perder un trozo: Velero

Velero habla con la API de Kubernetes, guarda los objetos en almacenamiento S3 y restaura lo que le pidas. Ese almacenamiento tiene que estar fuera del clúster que proteges. Con un fichero de credenciales en formato AWS:

```bash
velero install \
  --provider aws \
  --plugins velero/velero-plugin-for-aws:v1.15.0 \
  --bucket velero-backups \
  --secret-file ./credentials-velero \
  --backup-location-config region=minio,s3ForcePathStyle=true,s3Url=https://s3.ejemplo.lan:9000 \
  --use-node-agent \
  --use-volume-snapshots=false
```

Esa versión del plugin es la que [corresponde a Velero 1.19](https://github.com/velero-io/velero-plugin-for-aws#compatibility). Muchos tutoriales montan MinIO como destino, pero [su repositorio comunitario está archivado](https://github.com/minio/minio), así que para algo nuevo buscaría otro almacenamiento S3 que siga recibiendo parches.

Después, una copia diaria que se borra sola a los 30 días:

```bash
velero schedule create app-prod-diario \
  --schedule="0 3 * * *" \
  --include-namespaces app-prod \
  --default-volumes-to-fs-backup \
  --ttl 720h0m0s
```

`--default-volumes-to-fs-backup` es lo que mete el contenido de los volúmenes en el bucket. Los snapshots CSI son más rápidos, pero se quedan en el mismo backend que el volumen: si cae el Ceph o el NFS, caen con él.

## Tres huecos que no avisan

El primero: la copia de ficheros de Velero [no admite volúmenes `hostPath`](https://velero.io/docs/v1.19/file-system-backup/). El `local-path` que trae k3s [crea `hostPath` por defecto](https://github.com/rancher/local-path-provisioner), así que en un homelab típico puedes tener backups de todo menos de los datos. Comprueba con `velero backup describe --details` qué volúmenes aparecen.

El segundo: ese repositorio va cifrado con [una clave que es la misma en todas las instalaciones de Velero](https://velero.io/docs/v1.19/file-system-backup/). Quien pueda leer el bucket puede leer tu base de datos. Restringe el acceso como si no estuviera cifrado.

El tercero: copiar ficheros de una base de datos en marcha puede darte un conjunto incoherente. Para bases de datos, haz además un volcado (`pg_dump`, `mysqldump`) o usa el backup propio del operador.

Y una norma: un backup en `PartiallyFailed` es un backup fallido. Suele faltar justo lo que querías.

## Restaura antes de necesitarlo

La prueba barata es devolver el backup a otro namespace:

```bash
velero restore create prueba \
  --from-backup app-prod-diario-<marca-de-tiempo> \
  --namespace-mappings app-prod:app-prod-restore
```

Mira que los datos estén y que ningún Ingress choque con producción. La prueba buena es en un clúster vacío, apuntando al mismo bucket en modo solo lectura. Ahí descubres si las credenciales del bucket existían en algún sitio que no fuera el clúster que acabas de perder.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

Antes de decidir dónde va cada copia, repasa la [regla 3-2-1](strategy_321.md). La restauración de etcd, k3s con S3 y los hooks de consistencia están en la [página completa de backup de Kubernetes](https://docs.frikiteam.es/doc/backups/kubernetes_backup/).
