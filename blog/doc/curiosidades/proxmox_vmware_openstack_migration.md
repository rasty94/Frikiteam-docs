---
title: "Salir de VMware: cuándo Proxmox y cuándo OpenStack"
description: "VMware ya solo se vende por suscripción. Cómo decidir entre Proxmox VE y OpenStack según tu equipo, y qué mirar antes de mover la primera máquina."
updated: 2026-12-26
---

Llega la renovación de VMware y el presupuesto no se parece al del año pasado. Desde [diciembre de 2023](https://blogs.vmware.com/cloud-foundation/2024/01/22/vmware-end-of-availability-of-perpetual-licensing-and-saas-services/), ya con Broadcom, no se venden licencias perpetuas: o suscripción, o nada. Yo he pasado por las dos cosas, la renovación y la migración, y la situación actual con VMware me parece horrible.

En cuanto buscas alternativas salen dos nombres, Proxmox y OpenStack, casi siempre en la misma tabla. Es una comparación engañosa, porque no resuelven lo mismo.

## No son dos versiones de lo mismo

**Proxmox VE** es lo más parecido a lo que ya tienes: unos cuantos servidores, una interfaz web, máquinas virtuales, alta disponibilidad y copias. Quien administra vSphere se orienta rápido.

**OpenStack** es una nube. Tus usuarios piden máquinas, redes y discos por API, cada uno dentro de su proyecto y con su cuota. Por debajo hay un buen puñado de servicios que instalar, vigilar y actualizar.

Así que la pregunta útil es quién va a pedir las máquinas. Si las crea tu equipo de sistemas, Proxmox. Si las van a pedir otros equipos o clientes por su cuenta, y tienes gente dedicada a mantener la plataforma, OpenStack empieza a compensar.

Si dudas entre los dos, casi seguro que es Proxmox. OpenStack no se elige porque salga gratis: lo que te ahorras en licencias lo pagas en horas de gente que sepa operarlo.

## Cuánto cuesta

El software es libre en los dos casos. En Proxmox puedes pagar una suscripción por zócalo de CPU, que da acceso al repositorio estable y, desde el plan Basic, a soporte. A 26 de diciembre de 2026, [sus precios](https://www.proxmox.com/en/products/proxmox-virtual-environment/pricing) van de 120 € al año por zócalo en el plan Community a 1.100 € en el Premium.

Para VMware no pongo cifras: dependen de tu contrato, y cualquier número que leas en un blog será el de otro. Pide tu renovación por escrito y compárala con la suscripción de Proxmox más las semanas de trabajo de la migración. Esa segunda parte es la que se suele olvidar.

## Pasar una máquina a Proxmox

Desde Proxmox VE 8 hay un importador en la propia interfaz. Añades el ESXi como almacenamiento en Datacenter → Storage → Add → ESXi, eliges la máquina y le dices en qué disco y qué red va. La [guía oficial](https://pve.proxmox.com/wiki/Migrate_to_Proxmox_VE) lo explica paso a paso.

Antes de pulsar «Import», mira esto:

- Conéctate al ESXi directamente. A través de vCenter funciona, pero va mucho más lento.
- Consolida los snapshots, que también lo ralentizan.
- Si los discos están en vSAN, muévelos antes a otro datastore. Desde vSAN no se puede importar.
- El contenido de un vTPM no se migra. Si la máquina usa BitLocker, ten a mano la clave de recuperación.
- En Windows, deja instalados los controladores VirtIO antes de mover nada. Sin ellos puede no arrancar.

La máquina tiene que estar apagada en origen. Hay una opción de importación en vivo que la arranca en Proxmox mientras se copian los datos y acorta la parada, aunque no la elimina.

## Pasar una máquina a OpenStack

Aquí la herramienta es [`virt-v2v`](https://libguestfs.org/virt-v2v-output-openstack.1.html), que convierte la máquina y deja sus discos como volúmenes de Cinder. Tiene una rareza que conviene saber pronto: hay que ejecutarla dentro de una máquina virtual que ya esté en el propio OpenStack.

Y convertir discos es lo fácil. En una nube, las redes, los grupos de seguridad y las direcciones se definen de otra manera, y mucho de lo que tenías hecho a mano en vSphere habrá que rehacerlo.

## Por dónde empezaría

Por una máquina que no le importe a nadie. Impórtala, arráncala, hazle una copia y restáurala. Si la restauración funciona, ya sabes más de tu migración que con cualquier comparativa.

Deja el entorno antiguo encendido hasta que hayas restaurado, no solo copiado, algo importante en el nuevo.

## Para seguir

- [Instalar Proxmox VE 9 sobre Debian 13](proxmox_en_debian13.md), para montar el laboratorio
- [OpenStack: guía de la plataforma](../openstack/openstack_base.md), si has llegado hasta aquí pensando en la nube
