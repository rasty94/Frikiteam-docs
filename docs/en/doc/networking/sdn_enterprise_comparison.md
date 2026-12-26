---
title: "Enterprise SDN: OpenStack Neutron vs VMware NSX vs Cisco ACI"
description: "Enterprise SDN comparison: OpenStack Neutron, VMware NSX and Cisco ACI across architecture, micro-segmentation, licensing and use cases."
tags: ['networking', 'openstack', 'virtualization']
category: Networking
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: advanced
status: published
estimated_time: 11 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Networking fundamentals"
---

# Enterprise SDN: OpenStack Neutron vs VMware NSX vs Cisco ACI

Once a data center grows beyond a handful of static VLANs into dozens of isolated tenants, micro-segmentation and policies that follow workloads, configuring switches by hand stops scaling. The three major SDN platforms — OpenStack Neutron, VMware NSX and Cisco ACI — solve the same problem with very different architectures and costs. Here is how they compare.

## 🎯 Enterprise Use Cases

### **OpenStack Neutron - For Private Cloud**
- **Use case**: Multi-tenant private cloud with OpenStack integration
- **Benefit**: No licence fee, native OpenStack integration, open API

### **VMware NSX - For VMware Virtualization**
- **Use case**: Virtualized data center with vSphere/vCenter
- **Benefit**: Perfect VMware stack integration, micro-segmentation

### **Cisco ACI - For Enterprise Networks**
- **Use case**: Corporate network with existing Cisco equipment
- **Benefit**: Integration with Cisco infrastructure, advanced automation

## 🏗️ Technical Architecture

### **SDN Model**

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

### **OpenStack Neutron - Open SDN**
- **Architecture**: Plugin-based with ML2 (Modular Layer 2)
- **ML2 mechanisms**: OVN, Open vSwitch, SR-IOV, MacVTap (the Linux Bridge one [was removed in 2025.1](https://docs.openstack.org/releasenotes/neutron/2025.1.html))
- **Control plane**: RESTful API, integration with Keystone/Nova
- **Data plane**: Open vSwitch, DPDK for high performance

### **VMware NSX - Virtualized SDN**
- **Architecture**: SDN overlay with VXLAN/GENEVE
- **Components**: NSX Manager (including the control plane), transport nodes, Edge nodes
- **Integration**: Native with vSphere, vCenter
- **Security**: Distributed Firewall

### **Cisco ACI - Hardware SDN**
- **Architecture**: Spine-Leaf with Application Centric Infrastructure
- **Components**: APIC controller, spine/leaf switches
- **Integration**: Cisco UCS, ISE
- **Automation**: REST API, Python SDK, Ansible modules

## 📊 Detailed Comparison

| Aspect | OpenStack Neutron | VMware NSX | Cisco ACI |
|--------|-------------------|------------|-----------|
| **License** | Apache 2.0 | Proprietary | Proprietary |
| **Hardware** | Commodity | Commodity | Cisco Nexus |
| **How you pay** | No licence; you pay for operations (or your distro support) | Subscription, within [VCF or VMware Firewall](https://blogs.vmware.com/cloud-foundation/2024/01/22/vmware-end-of-availability-of-perpetual-licensing-and-saas-services/) | Nexus switches, APIC and licences |

### **Performance**

There are no comparative figures here: performance depends on hardware, NICs, offload and version. Measure the options you are evaluating in your own environment with the same method.

## 🚀 Implementation Guides

### **OpenStack Neutron - ML2 with OVN**

```ini
# ml2_conf.ini
[ml2]
mechanism_drivers = ovn
type_drivers = local,flat,vlan,geneve
project_network_types = geneve
extension_drivers = port_security
overlay_ip_version = 4
```

The rest (OVN databases, `ovn-controller` on the nodes, your distro's packages) is in the [OVN manual installation guide](https://docs.openstack.org/neutron/latest/install/ovn/manual_install.html).

```bash
# Example external network
openstack network create --external \
  --provider-physical-network physnet1 \
  --provider-network-type flat external-net

openstack subnet create --network external-net \
  --allocation-pool start=192.168.1.100,end=192.168.1.200 \
  --gateway 192.168.1.1 --no-dhcp \
  --subnet-range 192.168.1.0/24 external-subnet
```

### **VMware NSX**

Installation and configuration (transport zones, segments, Distributed Firewall) change between versions: follow the [official Broadcom documentation](https://techdocs.broadcom.com/us/en/vmware-cis/nsx.html) for yours.

### **Cisco ACI**

The fabric is bootstrapped from the APIC setup wizard, following Cisco documentation for your version. Policy is expressed as objects:

**Application Profile for web application:**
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

## 🔒 Security and Compliance

### **OpenStack Neutron**
- ✅ **Basic security**: Security groups, anti-spoofing
- ✅ **Extensions**: FWaaS, VPNaaS (load balancing is Octavia)
- ⚠️ **Limitation**: Security is not the main focus

### **VMware NSX**
- ✅ **Micro-segmentation**: Per-VM Distributed Firewall
- ✅ **Zero Trust**: Identity-based policies

### **Cisco ACI**
- ✅ **Contract-based security**: Policies between EPGs
- ✅ **Visibility**: Advanced analytics and telemetry
- ✅ **Integration**: With ISE, Stealthwatch

## 📈 Industry Use Cases

### **Public Sector/Education**
**Recommendation**: OpenStack Neutron
- No licence fee
- Multi-tenancy for departments

### **Financial Sector**
**Recommendation**: VMware NSX
- Advanced security required
- Regulatory compliance
- Integration with existing VMware stack

### **Telecom/Global Enterprise**
**Recommendation**: Cisco ACI
- Existing Cisco infrastructure
- Massive scalability
- Network automation

## 🔧 Troubleshooting and Monitoring

### **Neutron - Diagnostics**
```bash
# View agent status
openstack network agent list

# OVS logs
ovs-vsctl show
ovs-ofctl dump-flows br-int

# View ports and networks
openstack port list
openstack network list
```

### **NSX - Health Check**
```bash
# View controller status
get controllers
get control-cluster status

# View transport nodes
get transport-nodes
get transport-zones

# Debug flows
get logical-ports
get logical-switches
```

### **ACI - Troubleshooting**
```bash
# View fabric status
show fabric membership
show lldp neighbors

# View contracts
show contract
show zoning-rules

# Debug endpoint learning
show endpoint
show epg
```

## 🎯 Conclusion

**Choose OpenStack Neutron if:**
- Limited budget and private cloud
- Need complete OpenStack integration
- Open source ecosystem is important

**Choose VMware NSX if:**
- Already invested in VMware
- Advanced security is critical
- Need granular micro-segmentation

**Choose Cisco ACI if:**
- Existing Cisco infrastructure
- High-performance networks required
- Advanced automation and analytics

The choice depends on your current infrastructure, budget, and specific security and performance requirements.

## References

- [OpenStack Neutron: documentation](https://docs.openstack.org/neutron/latest/)
- [VMware NSX: documentation](https://techdocs.broadcom.com/us/en/vmware-cis/nsx.html)
- [Cisco ACI](https://www.cisco.com/c/en/us/solutions/data-center-virtualization/application-centric-infrastructure/index.html)
- [Proxmox — Software-Defined Networking (SDN)](../proxmox/sdn.md)
- [Proxmox vs VMware vs OpenStack: Migration to Open Source Solutions](../curiosidades/proxmox_vmware_openstack_migration.md)
- [OpenStack - Open and Scalable Cloud Infrastructure](../openstack/openstack_base.md)
