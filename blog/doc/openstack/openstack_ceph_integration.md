---
title: "Conectar OpenStack a Ceph sin acabar copiando discos enteros"
description: "Pools, usuarios cephx y los ficheros que espera Kolla-Ansible para usar un Ceph externo, con la comprobación que dice si las máquinas se clonan de verdad."
updated: 2026-12-26
---

Tienes OpenStack montado con Kolla-Ansible y un clúster Ceph aparte, y quieres que las imágenes, los volúmenes y los discos de las máquinas vivan en Ceph. La gracia de juntarlos es que una máquina nueva no copia la imagen: crea un clon que apunta a ella y solo guarda lo que cambie.

Se puede tener todo funcionando sin conseguir eso. Las máquinas arrancan, pero cada una descarga y vuelve a escribir la imagen entera, y no salta ningún error que te avise. Casi siempre es un permiso, una opción de Glance o el formato de la imagen.

## En Ceph: cuatro pools y tres usuarios

Parto de un clúster sano (`ceph -s` en `HEALTH_OK`) con una [versión con soporte](https://docs.ceph.com/en/latest/releases/). Cada pool hay que inicializarlo para RBD antes de usarlo, y el número de PG se lo dejo al autoescalado:

```bash
for p in images volumes vms backups; do
  ceph osd pool create $p
  rbd pool init $p
done
```

Los usuarios son los que propone la [guía de Ceph para OpenStack](https://docs.ceph.com/en/latest/rbd/rbd-openstack/):

```bash
ceph auth get-or-create client.glance mon 'profile rbd' \
  osd 'profile rbd pool=images' mgr 'profile rbd pool=images'

ceph auth get-or-create client.cinder mon 'profile rbd' \
  osd 'profile rbd pool=volumes, profile rbd pool=vms, profile rbd-read-only pool=images' \
  mgr 'profile rbd pool=volumes, profile rbd pool=vms'

ceph auth get-or-create client.cinder-backup mon 'profile rbd' \
  osd 'profile rbd pool=backups' mgr 'profile rbd pool=backups'
```

Fíjate en `profile rbd-read-only pool=images` del usuario `cinder`. Nova usará ese mismo usuario, y sin lectura sobre `images` no puede clonar desde allí.

## En Kolla: poner cada fichero donde lo busca

Con un Ceph externo, Kolla no lo instala ni lo gestiona: solo necesita saber que existe y tener la configuración y las claves. En `globals.yml` bastan tres líneas, porque los nombres de usuario y de pool de arriba son los que trae por defecto:

```yaml
# /etc/kolla/globals.yml
glance_backend_ceph: "yes"
cinder_backend_ceph: "yes"
nova_backend_ceph: "yes"
```

Las claves se sacan con `ceph auth get client.glance -o ceph.client.glance.keyring` (igual para las otras) y van en el nodo de despliegue con [esta disposición](https://docs.openstack.org/kolla-ansible/latest/reference/storage/external-ceph-guide.html):

```text
/etc/kolla/config/
  glance.conf
  glance/ceph.conf
  glance/ceph.client.glance.keyring
  cinder/ceph.conf
  cinder/cinder-volume/ceph.client.cinder.keyring
  cinder/cinder-backup/ceph.client.cinder.keyring
  cinder/cinder-backup/ceph.client.cinder-backup.keyring
  nova/ceph.conf
  nova/ceph.client.cinder.keyring
```

Hay un tropiezo tonto con `ceph.conf`: el que genera `ceph config generate-minimal-conf` lleva tabuladores al principio de las líneas y el lector de INI de Kolla se atraganta con ellos. Quítalos al copiarlo. Y si tu inventario no tiene ningún nodo en el grupo `[storage]`, añade los que vayan a ejecutar `cinder-volume` y `cinder-backup`.

Para que Glance diga a los demás dónde está cada imagen dentro de Ceph, hace falta esto:

```ini
# /etc/kolla/config/glance.conf
[DEFAULT]
show_image_direct_url = True
```

Esa opción expone la ubicación interna de las imágenes por la API. La guía de Kolla avisa de que puede ser un riesgo si Glance usa además otros backends que no sean Ceph.

```bash
kolla-ansible -i /etc/kolla/multinode prechecks
kolla-ansible -i /etc/kolla/multinode reconfigure --tags glance,cinder,nova
```

## La comprobación que importa

La imagen tiene que subirse en formato raw. Ceph [desaconseja arrancar máquinas desde qcow2](https://docs.ceph.com/en/latest/rbd/rbd-openstack/): la imagen se sube sin queja, pero no se puede clonar como necesitas.

```bash
# Imagen de prueba ya descargada (CirrOS)
qemu-img convert -f qcow2 -O raw cirros-0.6.2-x86_64-disk.img cirros.raw
openstack image create cirros-raw --file cirros.raw \
  --disk-format raw --container-format bare

# Crear una máquina desde la imagen
openstack server create --flavor m1.small --image cirros-raw \
  --network demo-net prueba

# En un nodo de Ceph
rbd ls vms
rbd info vms/<UUID>_disk
```

En la salida de `rbd info` busca una línea `parent:` que apunte al pool `images`. Si está, la máquina es un clon y todo encaja. Si no está, repasa por este orden el formato de la imagen, `show_image_direct_url` y los permisos con `ceph auth get client.cinder`.

Haz la misma prueba creando un volumen desde la imagen y mirando en `volumes`. Y antes de dar la plataforma por buena, crea una copia de seguridad de un volumen y restáurala: el usuario de `cinder-backup` no se ejercita de otra forma.

Sin probar en un entorno real: los comandos están contrastados con las guías de Ceph y de Kolla-Ansible.

## Para seguir

- [Integración OpenStack y Ceph en la documentación](https://docs.frikiteam.es/doc/openstack/openstack_ceph_integration/), con reglas CRUSH, cuotas de pool y diagnóstico servicio a servicio
- [Diagnosticar un clúster Ceph](../storage/ceph/troubleshooting_ceph.md), para cuando `ceph -s` deje de decir `HEALTH_OK`
