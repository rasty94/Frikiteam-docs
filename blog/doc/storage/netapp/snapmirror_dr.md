---
title: "SnapMirror en ONTAP: replicar es fácil, lo delicado es volver al origen"
description: "Montar una réplica entre dos clusters, activar el destino en un desastre y regresar sin perder lo escrito mientras tanto."
updated: 2026-12-26
---

Tienes snapshots cada hora en la cabina y duermes tranquilo, hasta que alguien pregunta qué pasa si lo que se pierde es la cabina. O el CPD entero. Los snapshots viven en el mismo sitio que los datos.

SnapMirror copia un volumen a otro cluster y, después de la primera vez, solo manda lo que ha cambiado. Montarlo lleva un rato. El problema suele aparecer el día que hay que usar la copia y, sobre todo, el día que hay que volver.

## Presentar los clusters

Cada nodo necesita una LIF de tipo `intercluster` que llegue a las del otro lado, con los puertos TCP 10000, 11104 y 11105 abiertos. Después se emparejan los clusters y, dentro de ellos, las SVM:

```text
# En el cluster origen (pide una frase de paso)
cluster peer create -peer-addrs 10.20.0.11,10.20.0.12 -ipspace Default

# En el cluster destino, con la misma frase
cluster peer create -peer-addrs 10.10.0.11,10.10.0.12 -ipspace Default

# En el destino
vserver peer create -vserver svm_dr -peer-vserver svm_prod -peer-cluster cluster_origen -applications snapmirror

# En el origen
vserver peer accept -vserver svm_prod -peer-vserver svm_dr
```

## Crear la réplica

El volumen de destino es de tipo `DP`, de solo lectura, y al menos tan grande como el original. Todo esto se lanza en el cluster de destino:

```text
volume create -vserver svm_dr -volume vol_datos_dr -aggregate aggr1_dr -size 500GB -type DP

snapmirror create -source-path svm_prod:vol_datos -destination-path svm_dr:vol_datos_dr -type XDP -policy MirrorAndVault -schedule hourly

snapmirror initialize -destination-path svm_dr:vol_datos_dr

snapmirror show
```

Elijo `MirrorAndVault` cuando solo hay un segundo cluster: mantiene una réplica al día para el desastre y además conserva los snapshots diarios y semanales. Para eso las etiquetas `snapmirror-label` de la política de snapshots del origen tienen que coincidir con las de la política de SnapMirror. Si no coinciden, la réplica avanza sin quejarse y el histórico no se guarda.

Ahora, antes de que haga falta, deja creadas en `svm_dr` las export policies, los igroups y las LIFs de datos. Es la diferencia entre montar un volumen y ponerte a diseñar permisos con todo caído.

## El día del desastre

El destino pasa a ser de lectura y escritura rompiendo la relación:

```text
# Solo si el origen sigue vivo (simulacro o parada planificada)
snapmirror update -destination-path svm_dr:vol_datos_dr

snapmirror quiesce -destination-path svm_dr:vol_datos_dr
snapmirror break -destination-path svm_dr:vol_datos_dr

# Publicar por NFS
volume mount -vserver svm_dr -volume vol_datos_dr -junction-path /vol_datos
volume modify -vserver svm_dr -volume vol_datos_dr -policy pol_proxmox_dr
```

Con iSCSI, en lugar de montar, mapeas la LUN al igroup de los hipervisores de contingencia.

## Volver

El origen ha resucitado y tiene sus datos de antes del incidente. La tentación es arrancar contra él. Si lo haces, todo lo escrito en destino durante la contingencia se queda atrás.

Primero hay que traerlo, invirtiendo el sentido de la réplica. Con los clientes parados en el origen y trabajando solo contra `svm_dr`, en el cluster origen:

```text
snapmirror create -source-path svm_dr:vol_datos_dr -destination-path svm_prod:vol_datos -type XDP -policy MirrorAndVault
snapmirror resync -destination-path svm_prod:vol_datos
```

> `resync` devuelve el volumen que recibe al último snapshot común. Lo que se escribiera en `vol_datos` después de ese snapshot y no llegara a replicarse se pierde. Si el origen puede tener datos que necesitas, cópialos fuera antes de lanzarlo.

El resync solo transfiere los cambios, pero necesita ese snapshot común. Si alguien lo borró a mano, toca copiar el volumen entero otra vez. Lo mismo si el origen se ha reconstruido desde cero.

Cuando `vol_datos` esté al día, eliges una ventana de corte. Paras las aplicaciones en destino y, en el cluster origen, haces la última pasada y lo activas:

```text
snapmirror update -destination-path svm_prod:vol_datos
snapmirror quiesce -destination-path svm_prod:vol_datos
snapmirror break -destination-path svm_prod:vol_datos
```

Ya puedes dar servicio desde el origen. Falta dejar la protección como estaba, en este orden:

```text
# En el cluster origen: borrar la relación inversa
snapmirror delete -destination-path svm_prod:vol_datos

# En el cluster destino: liberarla y rehacer la original
snapmirror release -destination-path svm_prod:vol_datos
snapmirror resync -destination-path svm_dr:vol_datos_dr
```

Es el orden del [procedimiento de NetApp](https://docs.netapp.com/us-en/ontap/data-protection/reactivate-original-source-volume-task.html). Termina con un `snapmirror show` y no des el incidente por cerrado hasta ver la relación original en `Snapmirrored`.

## Ensáyalo sin jugarte la réplica

Un simulacro con `break` sobre la relación real deja el destino escribible, y al hacer el resync se descarta lo que hayas escrito en la prueba. Para ensayar el arranque de las aplicaciones es más cómodo un FlexClone del destino, que no toca la replicación. La vuelta atrás practícala con un volumen de pruebas, entera, hasta que no tengas que mirar qué comando va en qué cluster.

Y de paso mira el `Lag Time` de `snapmirror show`. Una relación puede estar `Idle`, sin errores, y llevar horas de retraso.

SnapMirror no sustituye a las copias: un administrador equivocado o un atacante con acceso a los dos clusters puede llevarse ambos.

Los comandos están contrastados con la documentación de ONTAP, sin ejecutarlos en una cabina.

## Para seguir

La [página de SnapMirror de la documentación](https://docs.frikiteam.es/doc/storage/netapp/snapmirror_dr/) tiene la tabla de políticas y la de fallos habituales. Para vigilar el retraso sin mirarlo a mano, sigue con [Ansible y Harvest en ONTAP](automation_monitoring.md). Lo que SnapMirror no cubre está en la [estrategia 3-2-1](../../backups/strategy_321.md).
