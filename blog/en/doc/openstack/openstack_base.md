---
title: "What happens in OpenStack when you ask for a machine"
description: "Keystone, Glance, Nova, Neutron and friends explained by following one request: what each service does and how to start trying it."
updated: 2026-12-26
---

Someone tells you the company is going to build "a cloud with OpenStack" and you open the documentation: dozens of projects with names that say nothing. The quickest way to find your bearings is to follow a single request from start to finish.

[OpenStack](https://www.openstack.org/) is free software for building your own cloud. Your users ask for machines, networks and disks through a web UI or an API, each inside their project and with their quota, without opening a ticket with you. The request can be as short as this (the names are examples, and it has not been run against a real cloud):

```bash
openstack server create --image debian-13 --flavor m1.small \
  --network private --key-name mi-clave web01
```

## The journey

The first thing is knowing who you are. **Keystone** checks your credentials and gives you a token, and with it the other services know which project you are in and what you may do.

The request reaches **Nova**, which runs the machines. Before creating anything it has to decide which server has room: **Placement** keeps track of free CPU, memory and disk, and the Nova scheduler picks among the candidates.

The `debian-13` image is served by **Glance**, the image catalogue. The `private` network comes from **Neutron**, which creates a port for your machine, assigns it an address and applies security groups. With all that, the Nova agent on the chosen server starts the machine, usually on KVM.

If you also need a disk that outlives the machine, **Cinder** provides it. **Swift** stores files and backups as objects. The web UI that ties it together is **Horizon**, and **Heat** lets you describe several resources in a template and create them in one go.

The first five (Keystone, Glance, Placement, Nova and Neutron) are the minimum installed by the [official guide](https://docs.openstack.org/install-guide/openstack-services.html). The rest is added according to what your users need. Each service is one more thing to watch and upgrade, so start small.

## How to try it and how to deploy it

To poke around, [DevStack](https://docs.openstack.org/devstack/latest/) brings up a test OpenStack on a single machine. Use it on a dedicated VM or box: it changes the system a lot and is not meant for production.

For something that will stay, the usual approach is to lean on a tool. [Kolla-Ansible](https://docs.openstack.org/kolla-ansible/latest/) deploys the services in containers and OpenStack-Ansible takes a different approach, also with Ansible. If you prefer commercial support, there are options from Canonical, Red Hat or Mirantis. A new version comes out every six months; the latest is [2026.2 Hibiscus](https://releases.openstack.org/), from September 2026, so upgrading is part of the job from day one.

## When you do not need it

If the people creating machines are your own systems team and there are a few dozen of them, OpenStack is too much machinery: a Proxmox cluster will give you the same with far less to maintain. It pays off when several teams or customers serve themselves, you need to isolate them from each other and there are people who can devote themselves to operating it.

## Where to go next

- [The full page](https://docs.frikiteam.es/en/doc/openstack/openstack_base/), with modules, distributions and links.
- [Deploying OpenStack with Kolla-Ansible](kolla_deployment.md).
- [Proxmox or OpenStack when leaving VMware](../curiosidades/proxmox_vmware_openstack_migration.md).
