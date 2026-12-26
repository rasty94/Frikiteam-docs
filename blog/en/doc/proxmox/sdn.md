---
title: "The same network on every Proxmox node: VLAN, VXLAN and the MTU trap"
description: "How to declare a segment once with Proxmox VE SDN, when a VLAN is enough, when you need VXLAN, and why SSH hangs if you forget about MTU."
updated: 2026-12-26
---

You add a VLAN to a five-node cluster by editing five `/etc/network/interfaces` files. In one of them you type 130 where it should say 30. The virtual machine works perfectly until the day it migrates to that node and loses its network.

Proxmox VE SDN exists so that this cannot happen: you declare the network once, it is stored in `/etc/pve`, which the whole cluster shares, and every node generates its configuration from there.

## What you are going to touch

There are two pieces. A zone says how traffic travels between nodes, and inside it you create VNets, which are the bridges you plug machines into.

Before you start, check that `/etc/network/interfaces` on every node has the line `source /etc/network/interfaces.d/*`, because that is where SDN [puts what it generates](https://pve.proxmox.com/pve-docs/chapter-pvesdn.html). Since Proxmox VE 8.1 the packages come installed; on older versions you have to install `libpve-network-perl` yourself.

The same documentation warns that core SDN is fully supported, but IPAM with DHCP and routing with FRR are still marked as tech preview. With VLAN and VXLAN you depend on neither.

## If the switch can already do it, VLAN

This is the most common case. The physical bridge has to be VLAN-aware on every node:

```bash
# /etc/network/interfaces
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports eno1
    bridge-stp off
    bridge-fd 0
    bridge-vlan-aware yes
    bridge-vids 2-4094
```

Then you create the zone and the VNet under Datacenter → SDN. Underneath, it looks like this:

```ini
# /etc/pve/sdn/zones.cfg
vlan: lan
	bridge vmbr0
	ipam pve

# /etc/pve/sdn/vnets.cfg
vnet: srv30
	zone lan
	tag 30
	alias Internal servers
```

And here is the step that wastes the most time: none of this works yet. What you edit stays pending until you press Apply, or do it from the console:

```bash
pvesh set /cluster/sdn
cat /etc/network/interfaces.d/sdn
qm set 100 --net0 virtio,bridge=srv30
```

Do it with every node powered on and with quorum. A node that is missing at that moment keeps a different configuration, and you will not find out until a machine migrates there.

If there is no connectivity afterwards, look at the switch trunk first. VLAN 30 has to reach the port of every node, and SDN does not configure your switch.

## If the physical network must not know, VXLAN

VXLAN wraps frames in UDP packets between the nodes, so the segment exists even though the switch knows nothing about it:

```ini
# /etc/pve/sdn/zones.cfg
vxlan: overlay
	peers 10.10.10.1,10.10.10.2,10.10.10.3
	ipam pve
	mtu 1450

# /etc/pve/sdn/vnets.cfg
vnet: app100
	zone overlay
	tag 100
	alias Internal application network
```

`peers` lists every node, including the local one, and the IPs you put there decide which cable the traffic uses. Use a dedicated network. If you send it over the management one, it will share the link with corosync, and a large copy can cost you quorum. The `tag` is no longer a VLAN here, it is the segment identifier inside the tunnel. UDP port 4789 has to get through between nodes.

## MTU, which is where it breaks

VXLAN adds 50 bytes to every frame over IPv4, or 70 over IPv6. If your physical network runs at 1500, a 1550-byte packet does not fit and is dropped without warning.

The treacherous part is the symptom. Ping answers, SSH connects and then hangs as soon as you print a long listing, a web page loads halfway. It looks like anything but the network.

You have two ways out. The good one is jumbo frames (9000) along the whole path, leaving the machines at 1500. The other is to keep the network at 1500 and lower the zone and also every guest to 1450, through DHCP or by hand. A single one left at 1500 brings the problem back.

Check it before you call anything done, with a ping that cannot be fragmented:

```bash
ping -M do -s 8972 10.10.10.2   # only answers if the whole path has jumbo frames
ping -M do -s 1472 10.10.10.2   # 1500-byte packet: it has to answer
```

## What subnets do not do

In SDN you can attach a subnet to a VNet and give it a gateway. In a VLAN or VXLAN zone, typing that address does not make anyone answer on it: routing is still the job of your router or firewall.

Proxmox brings up the gateway in simple and EVPN zones. A simple zone is local to each node and works well for a lab. EVPN routes between several VNets and keeps the same gateway on every node, in exchange for BGP sessions, FRR and someone who can debug it with `vtysh`.

I would start with VLAN whenever the switch allows it, because every layer of encapsulation is one more thing that can fail. VXLAN, when you cannot touch the physical network. EVPN, only if you have several networks to route between and someone to look after it.

Whichever you pick, the final test is the same: migrate a machine from one node to another and check that it is still on its network.

The commands and files come from the documentation and are untested on a cluster.

## Keep going

- [The full SDN page](https://docs.frikiteam.es/en/doc/proxmox/sdn/), with IPAM, EVPN, firewall and a troubleshooting table
- [VM and container migration](migration_guide.md)
