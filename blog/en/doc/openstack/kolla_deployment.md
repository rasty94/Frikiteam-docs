---
title: "Your first OpenStack with Kolla-Ansible: what to decide before you deploy"
description: "A single machine, two network interfaces and the few globals.yml values you actually have to think about, on release 2026.2."
updated: 2026-12-26
---

You want your own OpenStack and you run into a dozen services, each with its own configuration. Kolla-Ansible puts them in containers and deploys them with Ansible, so the installation work shrinks a lot. What it does not do is decide for you, and the trouble you hit later usually comes from those decisions.

My advice is to start with a single machine, what Kolla calls *all-in-one*. You learn the whole cycle and, if something goes wrong, you reinstall it. High availability needs at least three controllers and can wait.

## Before touching anything

The [official guide](https://docs.openstack.org/kolla-ansible/latest/user/quickstart.html) asks for at least 2 network interfaces, 8 GB of RAM and 40 GB of disk. That is enough to start the services; to create machines inside you will want a good deal more.

The operating system matters. As of 26 December 2026 the current release is [OpenStack 2026.2 (Hibiscus)](https://releases.openstack.org/), and its [support matrix](https://docs.openstack.org/kolla-ansible/latest/user/support-matrix.html) accepts Ubuntu 24.04, Debian 13 and Rocky Linux 10. If you are following a tutorial with Ubuntu 22.04 and `kolla-ansible==17`, you are installing a 2023 release.

The two interfaces have different jobs. One carries management and has an IP. Neutron takes the other to send traffic outside, and **it must not have an IP**. If you hand it the interface you are connected to over SSH, you lock yourself out.

You also need a free IP on the management network, used by nobody and not handed out by DHCP. It will be the VIP where the APIs listen, even with a single node.

## Installing the tool

Everything goes in a virtual environment. These commands are for Ubuntu or Debian:

```bash
sudo apt install git python3-dev libffi-dev gcc libssl-dev libdbus-glib-1-dev python3-venv
python3 -m venv ~/kolla-venv
source ~/kolla-venv/bin/activate
pip install -U pip
pip install git+https://opendev.org/openstack/kolla-ansible@stable/2026.2

sudo mkdir -p /etc/kolla
sudo chown $USER:$USER /etc/kolla
cp -r ~/kolla-venv/share/kolla-ansible/etc_examples/kolla/* /etc/kolla
cp ~/kolla-venv/share/kolla-ansible/ansible/inventory/all-in-one ~/
kolla-ansible install-deps
kolla-genpwd
```

The last command fills `/etc/kolla/passwords.yml` with random passwords. Keep that file the way you would keep your house keys.

## What to think about in globals.yml

The file is long and almost everything is fine by default. To start, this is enough:

```yaml
kolla_base_distro: "ubuntu"
network_interface: "eno1"
neutron_external_interface: "eno2"
kolla_internal_vip_address: "10.0.10.100"
```

Replace the interface names with yours (`ip link` lists them) and the IP with the free one you set aside.

What I would leave for another day is Ceph, monitoring and centralised logging. Everything you enable adds containers, memory and places to fail. Watch out for two details if you follow old guides: Kolla [does not deploy Ceph](https://docs.openstack.org/kolla-ansible/latest/reference/storage/external-ceph-guide.html), it only connects to a cluster you already have, and Cinder needs a storage backend before you enable it.

## The deployment

Ansible needs your user to be able to run `sudo` without a password. With that, three steps in this order:

```bash
kolla-ansible bootstrap-servers -i ~/all-in-one
kolla-ansible prechecks -i ~/all-in-one
kolla-ansible deploy -i ~/all-in-one
```

`prechecks` is the one that saves the most grief. If it fails, fix what it says and run it again before going on. Running `deploy` over a red precheck only moves the error somewhere harder to read.

## Checking there is a cloud

```bash
pip install python-openstackclient \
  -c https://releases.openstack.org/constraints/upper/2026.2
kolla-ansible post-deploy -i ~/all-in-one
source /etc/kolla/admin-openrc.sh
openstack compute service list
openstack network agent list
```

If the services and agents show up as alive, you have a platform. To create a sample image, networks and flavors there is the `init-runonce` script in `~/kolla-venv/share/kolla-ansible/`. It is for testing only and ships with an external network that will not be yours, so pass it your values:

```bash
EXT_NET_CIDR=192.168.100.0/24 EXT_NET_GATEWAY=192.168.100.1 \
EXT_NET_RANGE='start=192.168.100.150,end=192.168.100.199' \
~/kolla-venv/share/kolla-ansible/init-runonce
```

Horizon lives on the VIP. With no further configuration it is plain HTTP, so do not expose it outside your network without [enabling TLS](https://docs.openstack.org/kolla-ansible/latest/admin/tls.html).

## When it fails

Each service is a container, so `docker ps -a` shows which one went down and `docker logs <name>` usually says why. If you change something in `globals.yml`, do not reinstall from scratch: apply the change with `kolla-ansible reconfigure -i ~/all-in-one`.

And a warning for later, because it is tempting: do not enable a firewall on the node that allows only SSH, the web and the APIs. The services talk over many more ports and the cluster goes down.

The walkthrough comes from the 2026.2 documentation and was not deployed on hardware for this text. That is why there are no timings or sample outputs.

## Where to go next

When the single node gets too small, the [deployment guide in the documentation](https://docs.frikiteam.es/en/doc/openstack/kolla_deployment/) covers multiple nodes, network design, TLS and upgrades. To keep it running afterwards there are the [day 2 operations](day2.md).
