---
title: "\"No valid host was found\": where to look in OpenStack before restarting anything"
description: "How to follow an instance in ERROR from the failure to the cause: the compute nodes, Placement, the scheduler filters and Kolla's logs."
updated: 2026-12-26
---

You ask for a machine, it takes a few seconds and shows up as `ERROR` with "No valid host was found". The message sounds like there is no room left. Sometimes that is it, but it also appears with half the cluster empty.

What it means is that the scheduler ran out of candidates. The job is to find out at which point, and the order matters. The examples assume a Kolla-Ansible deployment and administrator credentials. That is how I have always run it, and I have hit a bit of everything: configuration mistakes, bugs and missing documentation.

## The full message

```bash
openstack server show <server-id> -f value -c fault
openstack server event list <server-id>
```

The first confirms the error. The second gives you the request identifier, which starts with `req-` and lets you follow it through the logs of every service.

## Are the compute nodes alive?

```bash
openstack compute service list
```

A `nova-compute` that is `down` or `disabled` gets no machines, however empty it is. If it is `disabled`, ask before enabling it: someone may have left it that way for maintenance. If it is `down`, read its log on that node, in `/var/log/kolla/nova/nova-compute.log`, before restarting the container. Restart first and it may come back up and leave you not knowing why it fell.

## Does it fit anywhere?

Placement keeps the resource count. With the [`osc-placement` plugin](https://docs.openstack.org/osc-placement/latest/cli/index.html) you can ask it the same question the scheduler does, with the size of your flavor:

```bash
openstack --os-placement-api-version 1.10 allocation candidate list \
  --resource VCPU=2 --resource MEMORY_MB=4096 --resource DISK_GB=20
```

If it returns nothing, look at what each node has and how much it has handed out:

```bash
openstack resource provider list
openstack resource provider inventory list <uuid>
openstack resource provider usage show <uuid>
```

The inventory includes the oversubscription ratio (`allocation_ratio`) and what is reserved for the system. That is where you see whether memory, vCPUs or disk are short. Raising `ram_allocation_ratio` makes it fit on paper; the physical memory stays the same, so I would leave that until you know how much the machines really use.

Having candidates here does not guarantee anything either. The real request may ask for traits or restrictions this query does not carry.

## The filters

After Placement, the scheduler runs the candidates through [its filters](https://docs.openstack.org/nova/latest/admin/scheduling.html): availability zone, image properties, server groups. Its log says which one was left with none:

```bash
grep -E "returned 0 hosts|no allocation candidates" /var/log/kolla/nova/nova-scheduler.log
grep <req-id> /var/log/kolla/nova/*.log
```

`Got no allocation candidates from the Placement API` sends you back to the previous section. `Filter ... returned 0 hosts` gives you the filter's name, and with it you know what to check: the zone you asked for, an image property no node meets, an anti-affinity rule with more machines than hypervisors.

One detail that wastes time with Kolla: `docker logs nova_scheduler` is usually empty. [Most services do not write to standard output](https://docs.openstack.org/kolla-ansible/latest/user/troubleshooting.html); the files are in `/var/log/kolla/<service>/`.

## If the log does not explain it

The scheduler may have picked a node and the failure came later, when attaching the volume or the network. In that case the `req-` identifier shows up in the chosen node's `nova-compute.log`, and the error usually points at Cinder or Neutron, each with its own log folder.

When you change configuration, do it in `/etc/kolla/config/` and apply it with the command before the options:

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova
```

Editing the file inside the container lasts until the next start.

And a warning for when you are in a hurry: with the instance in `ERROR` it is tempting to delete ports or force volume states. Forcing a state changes the database, not what happens on the hypervisor, and it can leave two places writing to the same disk.

## Keep going

The [full troubleshooting guide](https://docs.frikiteam.es/en/doc/openstack/troubleshooting_openstack/) walks through Keystone, Neutron, Cinder, Glance and Heat. For what to watch before it fails, [day 2 operations](day2.md).
