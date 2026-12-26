---
title: "Tu primer clúster Ceph: tres servidores, cephadm y qué hace cada pieza"
description: "Qué son MON, OSD y MGR, qué pide Ceph a las máquinas y cómo levantar un clúster con cephadm sin que se quede con un disco que no querías."
updated: 2026-12-26
---

Tienes tres servidores con discos libres y quieres que funcionen como un solo almacenamiento, donde perder un disco o una máquina entera no sea perder datos. Ceph hace eso, y además lo sirve como disco de bloque, como sistema de ficheros o como objetos tipo S3.

A cambio pide que entiendas quién hace qué. Son pocas piezas y conviene conocerlas antes de teclear nada, porque los mensajes de error hablan de ellas.

## Las piezas

Cada disco de datos lo gestiona un demonio **OSD**, que guarda los datos, los replica y los reconstruye cuando algo falla. Los **monitores** (MON) mantienen el mapa del clúster y se ponen de acuerdo entre ellos; por eso se despliegan en número impar y hacen falta varios vivos para que haya mayoría. El **manager** (MGR) se ocupa de las métricas, el panel y la orquestación. Y si vas a usar CephFS, necesitas además un servidor de metadatos, el **MDS**.

Los datos se guardan en pools, y para cada pool decides cuántas copias quieres. Lo normal son tres, en tres máquinas distintas: de cada 3 TB en bruto te queda como mucho 1 TB útil.

## Antes de instalar

La [guía de cephadm](https://docs.ceph.com/en/latest/cephadm/install/) pide Python 3.9 o posterior (para Umbrella), Podman o Docker, LVM2, la hora sincronizada y discos vacíos. Con tres máquinas como mínimo para que las tres copias tengan dónde ir.

A 26 de diciembre de 2026 las series con soporte son Umbrella (21.2) y Tentacle (20.2). Si sigues un tutorial que instala Reef, ten en cuenta que [dejó de tener soporte en marzo](https://docs.ceph.com/en/latest/releases/).

## Levantar el clúster

Los comandos siguen la documentación oficial y no están probados en una máquina. En el primer nodo:

```bash
curl --fail --silent --show-error --remote-name --location https://download.ceph.com/rpm-21.2.2/el9/noarch/cephadm
chmod +x cephadm
sudo ./cephadm bootstrap --mon-ip <IP_DEL_PRIMER_NODO>
```

La ruta dice `el9`, pero ese fichero sirve también en otras distribuciones. El `bootstrap` deja un monitor y un manager en marcha.

Los otros dos nodos se añaden después. Ceph los gobierna por SSH, así que primero hay que copiarles la clave pública del clúster:

```bash
ssh-copy-id -f -i /etc/ceph/ceph.pub root@nodo2
sudo ./cephadm shell          # dentro tienes los comandos ceph
ceph orch host add nodo2 <IP_DE_NODO2>
```

Repítelo para el tercero.

## El paso que merece una pausa

Falta convertir los discos en OSD. Hay una orden que los coge todos, y antes de darla pregunto qué haría:

```bash
ceph orch apply osd --all-available-devices --dry-run
```

Lee la lista. Si aparece un disco que guardabas para otra cosa, no sigas. Y ten presente que sin `--dry-run` la orden no es de un solo uso: deja un servicio activo que también se quedará con cualquier disco vacío que enchufes más adelante.

```bash
ceph orch apply osd --all-available-devices
ceph -s
```

En `ceph -s` busca `HEALTH_OK`, los tres monitores en quorum y tantos OSD `up` e `in` como discos hayas entregado. Si aparece otra cosa, [por dónde mirar un HEALTH_WARN](troubleshooting_ceph.md) te ahorra dar palos de ciego.

Antes de meter datos que importen, apaga un nodo y mira qué pasa. Con tres máquinas el clúster debe seguir sirviendo, pero no tiene dónde rehacer la tercera copia hasta que vuelva. Es mejor descubrirlo así que un martes por la noche.

## Para seguir

- [Ceph: guía base](https://docs.frikiteam.es/doc/storage/ceph/ceph_base/), con la arquitectura y los pasos
- [Cuánto se puede llenar un clúster Ceph](ceph_tuning.md), antes de dar capacidad a nadie
