---
title: "«No valid host was found»: dónde mirar en OpenStack antes de reiniciar nada"
description: "Cómo seguir una instancia en ERROR desde el fallo hasta la causa: el compute, Placement, los filtros del scheduler y los logs de Kolla."
updated: 2026-12-26
---

Pides una máquina, tarda unos segundos y aparece en `ERROR` con un «No valid host was found». El mensaje suena a que no queda sitio. A veces es eso, pero también sale con medio clúster vacío.

Lo que quiere decir es que el scheduler se quedó sin candidatos. Toca averiguar en qué punto, y el orden importa. Los ejemplos suponen un despliegue con Kolla-Ansible y credenciales de administrador. Es como lo he llevado yo siempre, y me he encontrado de todo: fallos de configuración, bugs y documentación que faltaba.

## El mensaje completo

```bash
openstack server show <server-id> -f value -c fault
openstack server event list <server-id>
```

El primero confirma el error. El segundo te da el identificador de la petición, que empieza por `req-` y sirve para seguirla a través de los logs de todos los servicios.

## ¿Están vivos los compute?

```bash
openstack compute service list
```

Un `nova-compute` en `down` o `disabled` no recibe máquinas, por vacío que esté. Si está `disabled`, pregunta antes de activarlo: alguien pudo dejarlo así para hacer mantenimiento. Si está `down`, mira su log en ese nodo, en `/var/log/kolla/nova/nova-compute.log`, antes de reiniciar el contenedor. Si reinicias primero, puede que arranque y te quedes sin saber por qué cayó.

## ¿Cabe en alguna parte?

El recuento de recursos lo lleva Placement. Con el [plugin `osc-placement`](https://docs.openstack.org/osc-placement/latest/cli/index.html) puedes hacerle la misma pregunta que el scheduler, con el tamaño de tu flavor:

```bash
openstack --os-placement-api-version 1.10 allocation candidate list \
  --resource VCPU=2 --resource MEMORY_MB=4096 --resource DISK_GB=20
```

Si no devuelve nada, mira cuánto tiene y cuánto ha repartido cada nodo:

```bash
openstack resource provider list
openstack resource provider inventory list <uuid>
openstack resource provider usage show <uuid>
```

El inventario incluye la proporción de sobresuscripción (`allocation_ratio`) y lo reservado para el sistema. Ahí se ve si falta memoria, vCPU o disco. Subir `ram_allocation_ratio` hace que quepa sobre el papel; la memoria física sigue siendo la misma, así que yo lo dejaría para cuando sepas cuánto usan de verdad las máquinas.

Que haya candidatos aquí tampoco garantiza nada. La petición real puede pedir rasgos o restricciones que esta consulta no lleva.

## Los filtros

Después de Placement, el scheduler pasa los candidatos por [sus filtros](https://docs.openstack.org/nova/latest/admin/scheduling.html): zona de disponibilidad, propiedades de la imagen, grupos de servidores. Su log dice cuál se ha quedado sin ninguno:

```bash
grep -E "returned 0 hosts|no allocation candidates" /var/log/kolla/nova/nova-scheduler.log
grep <req-id> /var/log/kolla/nova/*.log
```

`Got no allocation candidates from the Placement API` manda de vuelta al apartado anterior. `Filter ... returned 0 hosts` da el nombre del filtro, y con él ya sabes qué revisar: la zona que pediste, una propiedad de la imagen que ningún nodo cumple, una regla de antiafinidad con más máquinas que hipervisores.

Un detalle que hace perder tiempo con Kolla: `docker logs nova_scheduler` suele salir vacío. [Casi ningún servicio escribe en la salida estándar](https://docs.openstack.org/kolla-ansible/latest/user/troubleshooting.html); los ficheros están en `/var/log/kolla/<servicio>/`.

## Si el log no lo explica

Puede que el scheduler eligiera un nodo y el fallo llegara después, al montar el volumen o la red. En ese caso el identificador `req-` aparece en `nova-compute.log` del nodo elegido, y el error suele apuntar a Cinder o a Neutron, cada uno con su carpeta de logs.

Cuando cambies configuración, hazlo en `/etc/kolla/config/` y aplícalo con la orden delante de las opciones:

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova
```

Editar el fichero dentro del contenedor dura hasta el siguiente arranque.

Y una advertencia para las prisas: con la instancia en `ERROR` es tentador borrar ports o forzar estados de volúmenes. Forzar un estado cambia la base de datos, no lo que pasa en el hipervisor, y puede dejarte dos sitios escribiendo en el mismo disco.

## Para seguir

La [guía completa de troubleshooting](https://docs.frikiteam.es/doc/openstack/troubleshooting_openstack/) recorre Keystone, Neutron, Cinder, Glance y Heat. Para lo que conviene vigilar antes de que falle, [operaciones de día 2](day2.md).
