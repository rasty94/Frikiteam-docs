---
title: "SDN Empresarial: OpenStack Neutron vs VMware NSX vs Cisco ACI"
description: "Comparativa de SDN empresarial: OpenStack Neutron, VMware NSX y Cisco ACI en arquitectura, microsegmentación, licencias y casos de uso."
tags: ['networking', 'openstack', 'virtualization']
updated: 2026-12-26
difficulty: advanced
estimated_time: 11 min
category: Redes
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Fundamentos de redes"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# SDN Empresarial: OpenStack Neutron vs VMware NSX vs Cisco ACI

En cuanto un centro de datos pasa de unas pocas VLANs estáticas a decenas de proyectos aislados, microsegmentación y políticas que siguen a la carga de trabajo, configurar switches a mano deja de escalar. Las tres grandes opciones de SDN —OpenStack Neutron, VMware NSX y Cisco ACI— resuelven el mismo problema con filosofías y costes muy distintos. Aquí las comparamos en detalle.

## 🎯 Casos de Uso Empresariales

### **OpenStack Neutron - Para Cloud Privado**
- **Caso de uso**: Cloud privado multi-tenant con integración OpenStack
- **Beneficio**: Sin coste de licencia, integración nativa con OpenStack, API abierta

### **VMware NSX - Para Virtualización VMware**
- **Caso de uso**: Data center virtualizado con vSphere/vCenter
- **Beneficio**: Integración perfecta con VMware stack, micro-segmentación

### **Cisco ACI - Para Redes Empresariales**
- **Caso de uso**: Red corporativa con equipos Cisco existentes
- **Beneficio**: Integración con infraestructura Cisco, automatización avanzada

## 🏗️ Arquitectura Técnica

### **Modelo de SDN**

```mermaid
graph TD
    A[OpenStack Neutron] --> B[ML2 Plugin]
    B --> C[OVN]
    B --> D[Open vSwitch]

    F[VMware NSX] --> G[NSX Manager]
    G --> I[Transport Nodes]
    I --> J[Edge Nodes]

    K[Cisco ACI] --> L[APIC Controller]
    L --> M[Spine Switches]
    M --> N[Leaf Switches]
    N --> O[Application Profiles]
```

### **OpenStack Neutron - SDN Abierto**
- **Arquitectura**: Plugin-based con ML2 (Modular Layer 2)
- **Mecanismos ML2**: OVN, Open vSwitch, SR-IOV, MacVTap (el de Linux Bridge [se retiró en 2025.1](https://docs.openstack.org/releasenotes/neutron/2025.1.html))
- **Control plane**: API RESTful, integración con Keystone/Nova
- **Data plane**: Open vSwitch, DPDK para alto rendimiento

### **VMware NSX - SDN Virtualizado**
- **Arquitectura**: SDN overlay con VXLAN/GENEVE
- **Componentes**: NSX Manager (con el plano de control), transport nodes, Edge nodes
- **Integración**: Nativa con vSphere, vCenter
- **Seguridad**: Distributed Firewall

### **Cisco ACI - SDN Hardware**
- **Arquitectura**: Spine-Leaf con Application Centric Infrastructure
- **Componentes**: APIC controller, spine/leaf switches
- **Integración**: Cisco UCS, ISE
- **Automatización**: REST API, Python SDK, Ansible modules

## 📊 Comparación Detallada

| Aspecto | OpenStack Neutron | VMware NSX | Cisco ACI |
|---------|-------------------|------------|-----------|
| **Licencia** | Apache 2.0 | Propietario | Propietario |
| **Hardware** | Commodity | Commodity | Cisco Nexus |
| **Cómo se paga** | Sin licencia; pagas operación (o el soporte de tu distribución) | Suscripción, dentro de [VCF o VMware Firewall](https://blogs.vmware.com/cloud-foundation/2024/01/22/vmware-end-of-availability-of-perpetual-licensing-and-saas-services/) | Switches Nexus, APIC y licencias |

### **Rendimiento**

Aquí no hay cifras comparativas: el rendimiento depende del hardware, las NIC, el offload y la versión. Mide las opciones que estés valorando en tu propio entorno y con la misma metodología.

## 🚀 Guías de Implementación

### **OpenStack Neutron - ML2 con OVN**

```ini
# ml2_conf.ini
[ml2]
mechanism_drivers = ovn
type_drivers = local,flat,vlan,geneve
project_network_types = geneve
extension_drivers = port_security
overlay_ip_version = 4
```

El resto (bases de datos OVN, `ovn-controller` en los nodos, paquetes de tu distribución) está en la [instalación manual de OVN](https://docs.openstack.org/neutron/latest/install/ovn/manual_install.html).

```bash
# Red externa de ejemplo
openstack network create --external \
  --provider-physical-network physnet1 \
  --provider-network-type flat external-net

openstack subnet create --network external-net \
  --allocation-pool start=192.168.1.100,end=192.168.1.200 \
  --gateway 192.168.1.1 --no-dhcp \
  --subnet-range 192.168.1.0/24 external-subnet
```

### **VMware NSX**

La instalación y la configuración (transport zones, segmentos, Distributed Firewall) cambian entre versiones: sigue la [documentación oficial de Broadcom](https://techdocs.broadcom.com/us/en/vmware-cis/nsx.html) para la tuya.

### **Cisco ACI**

El arranque del fabric se hace desde el asistente del APIC, siguiendo la documentación de Cisco para tu versión. Las políticas se expresan como objetos:

**Application Profile para aplicación web:**
```xml
<fvAp name="Web-App" descr="Web Application Profile">
  <fvAEPg name="Web-EPG" descr="Web Server EPG">
    <fvRsBd tnFvBDName="Web-BD"/>
    <fvRsDomAtt tDn="uni/phys-PhysDom"/>
  </fvAEPg>
  <fvAEPg name="App-EPG" descr="Application Server EPG">
    <fvRsBd tnFvBDName="App-BD"/>
    <fvRsDomAtt tDn="uni/phys-PhysDom"/>
  </fvAEPg>
</fvAp>
```

## 🔒 Seguridad y Compliance

### **OpenStack Neutron**
- ✅ **Seguridad básica**: Security groups, anti-spoofing
- ✅ **Extensiones**: FWaaS, VPNaaS (el balanceo de carga es Octavia)
- ⚠️ **Limitación**: Seguridad no es el foco principal

### **VMware NSX**
- ✅ **Micro-segmentación**: Distributed Firewall por máquina virtual
- ✅ **Zero Trust**: Identity-based policies

### **Cisco ACI**
- ✅ **Contract-based security**: Políticas entre EPGs
- ✅ **Visibility**: Analytics y telemetry avanzada
- ✅ **Integration**: Con ISE, Stealthwatch

## 📈 Casos de Uso por Industria

### **Sector Público/Educación**
**Recomendación**: OpenStack Neutron
- Sin coste de licencia
- Multi-tenancy para departamentos

### **Sector Financiero**
**Recomendación**: VMware NSX
- Seguridad avanzada requerida
- Compliance regulatorio
- Integración con VMware stack existente

### **Telecom/Empresa Global**
**Recomendación**: Cisco ACI
- Infraestructura Cisco existente
- Escalabilidad masiva
- Automatización de red

## 🔧 Troubleshooting y Monitoreo

### **Neutron - Diagnóstico**
```bash
# Ver estado agentes
openstack network agent list

# Logs OVS
ovs-vsctl show
ovs-ofctl dump-flows br-int

# Ver puertos y redes
openstack port list
openstack network list
```

### **NSX - Health Check**
```bash
# Ver estado controladores
get controllers
get control-cluster status

# Ver transport nodes
get transport-nodes
get transport-zones

# Debug flows
get logical-ports
get logical-switches
```

### **ACI - Troubleshooting**
```bash
# Ver estado fabric
show fabric membership
show lldp neighbors

# Ver contratos
show contract
show zoning-rules

# Debug endpoint learning
show endpoint
show epg
```

## 🎯 Conclusión

**Elige OpenStack Neutron si:**
- Presupuesto limitado y cloud privado
- Necesitas integración OpenStack completa
- Ecosistema open source es importante

**Elige VMware NSX si:**
- Ya tienes inversión en VMware
- Seguridad avanzada es crítica
- Necesitas micro-segmentación granular

**Elige Cisco ACI si:**
- Infraestructura Cisco existente
- Redes de alta performance requeridas
- Automatización y analytics avanzados

La elección depende de tu infraestructura actual, presupuesto y requisitos específicos de seguridad y rendimiento.

## Referencias

- [OpenStack Neutron: documentación](https://docs.openstack.org/neutron/latest/)
- [VMware NSX: documentación](https://techdocs.broadcom.com/us/en/vmware-cis/nsx.html)
- [Cisco ACI](https://www.cisco.com/c/en/us/solutions/data-center-virtualization/application-centric-infrastructure/index.html)
- [Proxmox — Redes definidas por software (SDN)](../proxmox/sdn.md)
- [Proxmox vs VMware vs OpenStack: Migración hacia Soluciones Open Source](../curiosidades/proxmox_vmware_openstack_migration.md)
- [OpenStack Guide: Complete Cloud Platform Overview](../openstack/openstack_base.md)
