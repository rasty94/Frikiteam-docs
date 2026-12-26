---
title: "Proxmox vs VMware vs OpenStack: Migración hacia Soluciones Open Source"
description: "Comparativa entre Proxmox VE, VMware y OpenStack para planificar una migración realista a virtualización open source."
tags: ['documentation', 'proxmox', 'openstack', 'virtualization', 'migration']
updated: 2026-12-26
difficulty: advanced
estimated_time: 6 min
category: General
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conocimientos básicos de DevOps"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Proxmox vs VMware vs OpenStack: Migración hacia Soluciones Open Source

## Contexto

Broadcom completó la compra de VMware en noviembre de 2023 y VMware [dejó de vender licencias perpetuas](https://blogs.vmware.com/cloud-foundation/2024/01/22/vmware-end-of-availability-of-perpetual-licensing-and-saas-services/): ahora se vende por suscripción y con el catálogo agrupado en menos productos. Cuánto te afecta depende de tu contrato.

Proxmox VE y OpenStack no resuelven lo mismo. Proxmox es una plataforma de virtualización para un equipo que administra sus máquinas; OpenStack es una nube donde los usuarios piden recursos por API.

## Comparativa técnica

| Aspecto | Proxmox VE | VMware vSphere | OpenStack |
|---------|------------|----------------|-----------|
| **Licencia** | AGPLv3 | Propietaria, por suscripción | Apache 2.0 |
| **Hipervisor** | KVM | ESXi | Varios; lo habitual es KVM |
| **Contenedores** | LXC integrado | Kubernetes mediante productos de VMware sobre el hipervisor | Con proyectos como Magnum |
| **Soporte comercial** | Suscripción opcional por zócalo | Con la suscripción | Distribuciones y proveedores |
| **Operación** | Interfaz web, clúster propio | vCenter | Muchos servicios que desplegar y mantener |

## Proxmox VE

Reúne máquinas virtuales (KVM) y contenedores (LXC), almacenamiento (entre otros ZFS y Ceph), alta disponibilidad, migración en vivo y copias de seguridad, que se pueden combinar con Proxmox Backup Server. Las funciones están disponibles sin suscripción; la suscripción da acceso al repositorio empresarial y, según el plan, a soporte.

Encaja cuando las máquinas las crea tu propio equipo de sistemas, desde un homelab hasta un clúster de varios nodos.

## OpenStack

Es un conjunto de servicios (cómputo, red, almacenamiento, identidad, imágenes) con API, proyectos aislados y cuotas. A cambio, hay que instalarlo, vigilarlo y actualizarlo, y eso pide personas dedicadas.

Compensa cuando otros equipos o clientes van a pedir recursos por su cuenta.

## Migración

### De VMware a Proxmox VE

La [guía oficial](https://pve.proxmox.com/wiki/Migrate_to_Proxmox_VE) describe el importador de ESXi (se añade como almacenamiento en Datacenter → Storage → Add → ESXi), la importación de OVF y la de discos sueltos. Antes de importar:

- Conecta al ESXi directamente: a través de vCenter es mucho más lento.
- Consolida los snapshots.
- Los discos en vSAN no se pueden importar: muévelos antes a otro datastore.
- El estado del vTPM no se migra: ten a mano las claves de recuperación (por ejemplo, de BitLocker).
- En Windows, instala los controladores VirtIO antes de mover la máquina.
- La máquina de origen debe estar apagada. La importación en vivo acorta la parada, no la elimina.

### De VMware a OpenStack

[`virt-v2v`](https://libguestfs.org/virt-v2v-output-openstack.1.html) convierte la máquina y deja sus discos como volúmenes de Cinder; con salida a OpenStack tiene que ejecutarse dentro de una máquina virtual de ese mismo OpenStack. `qemu-img` sirve si solo necesitas convertir el formato de un disco. Las redes, los grupos de seguridad y las direcciones hay que rediseñarlos en la nube.

### Orden recomendado

1. Inventaría las máquinas y sus dependencias.
2. Migra primero una máquina sin importancia, haz una copia y restáurala.
3. Migra por grupos de servicio y valida cada aplicación.
4. Mantén el entorno antiguo hasta haber probado la restauración en el nuevo.

## Costes

El software de Proxmox VE y OpenStack no tiene coste de licencia; sí lo tienen el soporte que contrates, el hardware y las horas de migración y operación. Consulta los [precios de suscripción de Proxmox](https://www.proxmox.com/en/products/proxmox-virtual-environment/pricing) y pide por escrito la renovación de VMware y el presupuesto de soporte de la distribución de OpenStack que valores.

## Referencias

- [Proxmox VE: documentación](https://pve.proxmox.com/pve-docs/)
- [Proxmox VE: foro](https://forum.proxmox.com/)
- [Migrar a Proxmox VE](https://pve.proxmox.com/wiki/Migrate_to_Proxmox_VE)
- [OpenStack: documentación](https://docs.openstack.org/)
- [virt-v2v: salida a OpenStack](https://libguestfs.org/virt-v2v-output-openstack.1.html)
- [SDN Empresarial: OpenStack Neutron vs VMware NSX vs Cisco ACI](../networking/sdn_enterprise_comparison.md)
- [Proxmox](../proxmox/proxmox_base.md)
- [OpenStack](../openstack/openstack_base.md)
