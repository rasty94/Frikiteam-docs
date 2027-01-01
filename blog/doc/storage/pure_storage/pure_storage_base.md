---
title: "Un FlashArray sin volúmenes huérfanos: hosts, snapshots y Ansible"
description: "Cómo ordenar un array de Pure Storage, ahora Everpure, para saber de quién es cada volumen, qué se copia y qué no está protegido."
updated: 2027-01-01
---

Abres la consola del array y hay un volumen llamado `test2`, de dos teras, conectado a un host que ya nadie reconoce. ¿Se puede borrar? Nadie lo sabe, así que se queda, con sus snapshots.

Eso no lo arregla el hardware. Se arregla creando las cosas siempre igual y con nombres que expliquen para qué son.

Antes de nada, un cambio de nombre que te vas a encontrar: Pure Storage [se llama ahora Everpure](https://www.everpuredata.com/), y su colección de Ansible ha pasado de `purestorage.flasharray` a [`everpure.flasharray`](https://github.com/Everpure-Ansible/FlashArray-Collection/blob/master/CHANGELOG.rst). Si tienes playbooks con el nombre antiguo, está marcado como obsoleto y toca cambiarlo.

## Cuatro objetos

Un volumen es un disco fino, con nombre y tamaño. Un host es la lista de identificadores (IQN, WWN o NQN) de una máquina que consume almacenamiento. Un host group junta varios hosts que comparten volúmenes, como los nodos de un clúster. Y un protection group reúne volúmenes con su calendario de snapshots y, si quieres, un destino de réplica.

La regla que más problemas ahorra: en un clúster, conecta los volúmenes al host group y no a cada host. Añadir un nodo pasa a ser meterlo en el grupo, y todos ven cada volumen con el mismo número de LUN.

## Que lo cree un playbook

Creado a mano, cada volumen sale como le apetece al que esté de guardia. Con Ansible queda escrito quién es quién. Necesitas la colección y el SDK de Python:

```bash
ansible-galaxy collection install everpure.flasharray
pip install py-pure-client
```

```yaml
# provision.yml
- hosts: localhost
  gather_facts: false
  vars:
    fa: &fa
      fa_url: flasharray.lab.example
      api_token: REEMPLAZA_POR_TU_TOKEN
  tasks:
    - name: Volumen para la base de datos
      everpure.flasharray.purefa_volume:
        <<: *fa
        name: db-prod
        size: 2T

    - name: Host con su iniciador y el volumen presentado
      everpure.flasharray.purefa_host:
        <<: *fa
        name: esx01
        iqn:
          - iqn.2026-01.lab.example:esx01
        volume: db-prod
```

Guarda el token con `ansible-vault` antes de que el fichero llegue a Git. Y ten presente que la lista `iqn` es la lista completa: el [módulo](https://docs.ansible.com/projects/ansible/latest/collections/everpure/flasharray/purefa_host_module.html) ajusta el host para que coincida, así que quita los que no estén.

En el lado del host, configura multipath con la política que recomiende el fabricante para tu sistema. Sin él verás cada LUN repetido, una vez por camino.

## La capacidad que ves no es la que gastas

Los volúmenes son finos y el array deduplica y comprime. Un volumen de 2 TiB no ocupa 2 TiB, y por eso puedes prometer más espacio del que tienes. El número que hay que vigilar es el espacio físico libre.

Cuánto se reduce depende de los datos. Máquinas virtuales parecidas entre sí se reducen mucho; lo que llega ya comprimido o cifrado, casi nada. Si cifras dentro del invitado, pierdes buena parte de esa ventaja, así que decídelo antes de dimensionar. Y activa `discard` o programa `fstrim`, porque sin eso el array no se entera de lo que has borrado.

## Snapshots que protegen de algo

Crear un snapshot casi no cuesta. Antes de una actualización puedes sacar uno y clonarlo para probar:

<!-- sin-validar: fragmento que usa el alias *fa definido en un bloque anterior -->
```yaml
    # más tareas del mismo playbook
    - name: Snapshot antes de actualizar
      everpure.flasharray.purefa_snap:
        <<: *fa
        name: db-prod
        suffix: pre-upgrade

    - name: Clon del snapshot para pruebas
      everpure.flasharray.purefa_snap:
        <<: *fa
        name: db-prod
        suffix: pre-upgrade
        target: db-test
        state: copy
```

Ese snapshot guarda el disco como si hubieras tirado del cable. Para una base de datos, avísala antes o usa su propio modo de copia.

Para lo recurrente, usa protection groups y olvídate del cron. Haz uno por carga, porque la retención de una base de datos no tiene nada que ver con la de un volumen de ISOs, y ponles nombres como `pg-prod` o `k8s-dev`.

Y lo que no conviene olvidar: un snapshot en el mismo array desaparece con el array. Necesitas réplica a otro o una copia fuera. Las opciones de réplica síncrona o casi síncrona dependen del modelo, la licencia y la versión de Purity, así que confírmalas antes de diseñar nada encima.

## Si el consumidor es Kubernetes

Aquí los volúmenes los pide el clúster, a través del driver Portworx CSI (PX-CSI). Con el driver instalado, una StorageClass para volúmenes de bloque [se ve así](https://docs.portworx.com/portworx-csi/reference/storage-class):

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: pure-bloque
provisioner: pxd.portworx.com
parameters:
  backend: pure_block
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
reclaimPolicy: Retain
```

Si vienes del antiguo Pure Service Orchestrator, el `provisioner: pure-csi` ya no es el que toca. `Retain` hace que borrar un PVC por error no borre los datos. También significa que alguien tiene que limpiar los volúmenes que sobren, o volverás a tu `test2`.

Compara los ejemplos con la documentación de tus versiones antes de usarlos.

## Para seguir

- [La guía completa del FlashArray](https://docs.frikiteam.es/doc/storage/pure_storage/pure_storage_base/), con réplica, monitorización y diagnóstico
- [La estrategia 3-2-1](../../backups/strategy_321.md), para lo que el array no cubre
