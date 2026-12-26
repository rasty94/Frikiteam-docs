---
title: "Neutron, NSX o ACI: la red la decide lo que ya tienes montado"
description: "Qué resuelve cada una, qué te obliga a comprar o a operar y en qué caso elegiría cada SDN."
updated: 2026-12-26
---

Cada proyecto nuevo pide su red, sus reglas y su aislamiento, y el equipo de red sigue dando de alta VLAN a mano. Cuando empiezas a mirar redes definidas por software salen tres nombres en la misma tabla: OpenStack Neutron, VMware NSX y Cisco ACI.

Las tres separan inquilinos y aplican políticas por software. Cambia mucho dónde viven y quién las opera, y eso suele decidir antes que cualquier lista de funciones.

## Neutron, si tu plataforma es OpenStack

Neutron es el servicio de red de OpenStack. Cada proyecto crea sus redes, subredes, routers y grupos de seguridad por API, sin pedir una VLAN a nadie. Por debajo trabaja con distintos mecanismos; hoy miraría primero [OVN](https://docs.openstack.org/neutron/latest/install/ovn/manual_install.html), que hace redes superpuestas con Geneve. Si tienes un despliegue antiguo sobre Linux Bridge, ojo: ese controlador [se retiró en la versión 2025.1](https://docs.openstack.org/releasenotes/neutron/2025.1.html) y hay que migrar antes de actualizar.

Es software libre y funciona sobre hardware corriente. La factura llega en horas: alguien tiene que entender OVS u OVN cuando un paquete no llega. Fuera de OpenStack no tiene mucho sentido plantearlo, así que la decisión previa es si quieres una nube. De eso va [salir de VMware](../curiosidades/proxmox_vmware_openstack_migration.md).

## NSX, si vives en vSphere

NSX pone la red y el cortafuegos dentro del hipervisor. Su gracia es la microsegmentación: el [cortafuegos distribuido](https://techdocs.broadcom.com/us/en/vmware-cis/nsx.html) filtra junto a cada máquina virtual, de modo que dos servidores de la misma subred pueden tener prohibido hablarse sin pasar por un cortafuegos central.

El condicionante es comercial. Desde que Broadcom [pasó VMware a suscripciones](https://blogs.vmware.com/cloud-foundation/2024/01/22/vmware-end-of-availability-of-perpetual-licensing-and-saas-services/), NSX se vende dentro de VMware Cloud Foundation y de VMware Firewall. Antes de diseñar nada, pide el precio de lo que de verdad tendrías que contratar. Y si estás pensando en salir de VMware, meter NSX ahora te ata más.

## ACI, si la red es Cisco y física

ACI está en otro sitio: es el propio fabric de switches Nexus, en topología spine y leaf, gobernado desde un controlador llamado APIC. Defines grupos de *endpoints* y contratos que dicen qué puede hablar con qué, y los switches lo aplican.

Sirve igual para máquinas físicas que virtuales, que es su punto fuerte. A cambio requiere ese hardware y un equipo de red dispuesto a cambiar de forma de trabajar. Traducir las VLAN de siempre a un modelo de contratos lleva más diseño del que parece.

## Cómo elegiría

Si la respuesta a «qué plataforma de cómputo tienes» es OpenStack, Neutron con OVN. Si es vSphere, vas a seguir en él y necesitas aislar máquinas entre sí, NSX. Si lo que tienes es un centro de datos con mucho servidor físico y la red la lleva un equipo Cisco, ACI.

Y puede que la respuesta sea ninguna. Con un puñado de servidores y unas redes que cambian dos veces al año, unas VLAN bien documentadas y un buen cortafuegos dan menos trabajo. En un clúster de Proxmox, su propia [SDN](../proxmox/sdn.md) cubre lo básico.

Desconfía de las tablas con estrellas y de las cifras de rendimiento sin método, hardware ni versión. Si el caudal o la latencia deciden tu compra, pide una maqueta y mídela con tu tráfico.

## Para seguir

La [comparativa completa en la documentación](https://docs.frikiteam.es/doc/networking/sdn_enterprise_comparison/) entra en arquitectura, ejemplos de configuración y diagnóstico. Si tu camino va por la nube, [la guía de OpenStack](../openstack/openstack_base.md).
