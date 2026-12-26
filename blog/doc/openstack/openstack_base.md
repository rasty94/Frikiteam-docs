---
title: "Qué pasa en OpenStack cuando pides una máquina"
description: "Keystone, Glance, Nova, Neutron y compañía explicados siguiendo una petición: qué hace cada servicio y cómo empezar a probarlo."
updated: 2026-12-26
---

Alguien te dice que en la empresa van a montar «una nube con OpenStack» y abres la documentación: decenas de proyectos con nombres que no dicen nada. La forma más rápida de orientarse es seguir una sola petición de principio a fin.

[OpenStack](https://www.openstack.org/) es software libre para montar tu propia nube. Tus usuarios piden máquinas, redes y discos por una web o una API, cada uno dentro de su proyecto y con su cuota, sin abrirte un tique. La petición puede ser tan corta como esta (los nombres son de ejemplo, y no se ha ejecutado contra una nube real):

```bash
openstack server create --image debian-13 --flavor m1.small \
  --network private --key-name mi-clave web01
```

## El recorrido

Lo primero es saber quién eres. **Keystone** comprueba tus credenciales y te da un token, y con él los demás servicios saben en qué proyecto estás y qué puedes hacer.

La petición llega a **Nova**, que gobierna las máquinas. Antes de crear nada hay que decidir en qué servidor cabe: **Placement** lleva la cuenta de la CPU, la memoria y el disco libres, y el planificador de Nova elige entre los candidatos.

La imagen `debian-13` la sirve **Glance**, el catálogo de imágenes. La red `private` la pone **Neutron**, que crea un puerto para tu máquina, le asigna dirección y aplica los grupos de seguridad. Con todo eso, el agente de Nova del servidor elegido arranca la máquina, normalmente sobre KVM.

Si además necesitas un disco que sobreviva a la máquina, lo da **Cinder**. Para guardar ficheros y copias como objetos está **Swift**. La web que junta todo es **Horizon**, y **Heat** permite describir varios recursos en una plantilla y crearlos de una vez.

Los cinco primeros (Keystone, Glance, Placement, Nova y Neutron) son el mínimo que instala la [guía oficial](https://docs.openstack.org/install-guide/openstack-services.html). El resto se añade según lo que tus usuarios necesiten. Cada servicio es una pieza que vigilar y actualizar, así que empieza corto.

## Cómo probarlo y cómo desplegarlo

Para curiosear, [DevStack](https://docs.openstack.org/devstack/latest/) levanta un OpenStack de pruebas en una sola máquina. Úsalo en una VM o un equipo dedicado: cambia mucho el sistema y no está pensado para producción.

Para algo que vaya a quedarse, lo habitual es apoyarse en una herramienta. [Kolla-Ansible](https://docs.openstack.org/kolla-ansible/latest/) despliega los servicios en contenedores y OpenStack-Ansible sigue otro enfoque, también con Ansible. Si prefieres soporte comercial, hay opciones de Canonical, Red Hat o Mirantis. Sale una versión nueva cada seis meses; la última es la [2026.2 Hibiscus](https://releases.openstack.org/), de septiembre de 2026, así que la actualización es parte del trabajo desde el primer día.

## Cuándo no te hace falta

Si quien crea las máquinas es tu propio equipo de sistemas y son unas decenas, OpenStack es demasiada maquinaria: un clúster de Proxmox te dará lo mismo con mucho menos que mantener. Compensa cuando hay varios equipos o clientes que se sirven solos, necesitas aislarlos entre sí y hay personas que puedan dedicarse a operarlo.

## Para seguir

- [La página completa](https://docs.frikiteam.es/doc/openstack/openstack_base/), con módulos, distribuciones y enlaces.
- [Desplegar OpenStack con Kolla-Ansible](kolla_deployment.md).
- [Proxmox o OpenStack al salir de VMware](../curiosidades/proxmox_vmware_openstack_migration.md).
