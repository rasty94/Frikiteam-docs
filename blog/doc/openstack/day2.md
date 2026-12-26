---
title: "OpenStack ya está desplegado: tres operaciones que ensayar antes de necesitarlas"
description: "Copiar la base de datos, vaciar un nodo de cómputo y actualizar con Kolla-Ansible sin llevarte sorpresas."
updated: 2026-12-26
---

El despliegue terminó, lanzaste una instancia y respondió al ping. Unas semanas después un nodo pide memoria nueva, sale un parche y alguien pregunta si hay copia de la base de datos. Ahí empieza el trabajo de verdad.

De todo lo que se puede hacer en esa fase, yo ensayaría tres cosas con calma, porque son las que se acaban haciendo con prisa. Los ejemplos son para un despliegue con Kolla-Ansible.

## 1. Copiar la base de datos

En MariaDB está el inventario de tu nube: usuarios, redes, volúmenes, qué instancia vive dónde. Si la pierdes, las VMs pueden seguir encendidas y tú sin saber gobernarlas.

Kolla-Ansible trae [copias en caliente con Mariabackup](https://docs.openstack.org/kolla-ansible/latest/admin/mariadb-backup-and-restore.html). Se activa con `enable_mariabackup: true` en `globals.yml`:

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode -t mariadb
kolla-ansible mariadb-backup -i /etc/kolla/multinode
```

Kolla no programa las copias, así que te toca el cron. Y el resultado se queda en el volumen `mariadb_backup` de uno de los nodos: hay que sacarlo de ahí. Copia también `/etc/kolla`, con el inventario y `passwords.yml`, y trátalo como lo que es, un fichero con todas las llaves.

La restauración es manual, con la base de datos parada. Lee el procedimiento antes, no el día que haga falta.

## 2. Vaciar un nodo para tocarlo

Primero se le dice al planificador que no mande nada nuevo. Después se mueven las instancias en caliente:

```bash
openstack compute service set --disable \
  --disable-reason "Mantenimiento" compute01 nova-compute

for vm in $(openstack server list --all-projects --host compute01 -f value -c ID); do
  openstack server migrate --live-migration $vm --wait
done

openstack server list --all-projects --host compute01
```

El `--all-projects` es el detalle que importa. Sin él solo ves las instancias de tu proyecto, la lista sale vacía y reinicias un nodo con máquinas de otros encendidas. Las que estén apagadas necesitan migración en frío y confirmarla con `openstack server migration confirm`.

Antes de empezar, mira que en el resto quepa lo que vas a mover. Al terminar, `openstack compute service set --enable compute01 nova-compute`.

## 3. Actualizar

OpenStack saca versión cada seis meses y una de cada dos es [SLURP](https://releases.openstack.org/), que permite saltar la intermedia. Con ritmo anual vas de SLURP a SLURP: 2024.1, 2025.1, 2026.1. No saltes más que eso.

Lee las notas de versión y saca la copia. Después:

```bash
pip install --upgrade git+https://opendev.org/openstack/kolla-ansible@stable/<release>
kolla-ansible install-deps

# fusiona globals.yml, inventario y contraseñas nuevas (ver abajo)

kolla-ansible pull -i /etc/kolla/multinode
kolla-ansible prechecks -i /etc/kolla/multinode
kolla-ansible upgrade -i /etc/kolla/multinode
```

En un salto SLURP toca subir también `ansible-core`. Y las contraseñas de los servicios nuevos se añaden con `kolla-genpwd` sobre el fichero de ejemplo de la versión nueva y `kolla-mergepwd` para conservar las tuyas, [como explica la guía](https://docs.openstack.org/kolla-ansible/latest/user/operating-kolla.html). La misma guía desaconseja usar `--limit` al actualizar.

No cuentes con volver atrás. Kolla-Ansible no documenta cómo bajar de versión, y la base de datos ya habrá migrado. Tu plan de retirada es la copia del primer punto. Si puedes, ensaya la subida en un entorno de pruebas.

## Dos cosas que parecen limpieza y no lo son

Los scripts que borran "recursos huérfanos" en bucle son tentadores. Un puerto sin instancia puede ser la IP virtual de un balanceador, y una floating IP sin asignar, una que alguien tiene reservada y apuntada en un DNS. Lista, mira y borra a mano.

Lo mismo con las contraseñas. Cambiar `database_password` en `passwords.yml` y lanzar un `reconfigure` no basta: [requiere pasos manuales](https://docs.openstack.org/kolla-ansible/latest/admin/password-rotation.html) antes.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

Si algo falla, empieza por [los problemas frecuentes de OpenStack](troubleshooting_openstack.md). La monitorización, las alertas, la capacidad y el resto de tareas periódicas están en la [página completa de operaciones día 2](https://docs.frikiteam.es/doc/openstack/day2/).
