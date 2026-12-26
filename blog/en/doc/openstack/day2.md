---
title: "OpenStack is deployed: three operations to rehearse before you need them"
description: "Back up the database, drain a compute node and upgrade with Kolla-Ansible without nasty surprises."
updated: 2026-12-26
---

The deployment finished, you launched an instance and it answered the ping. A few weeks later a node needs more memory, a patch comes out and someone asks whether there is a copy of the database. That is where the real work starts.

Of everything you can do at that stage, I would rehearse three things calmly, because they are the ones you end up doing in a hurry. The examples are for a Kolla-Ansible deployment.

## 1. Back up the database

MariaDB holds the inventory of your cloud: users, networks, volumes, which instance lives where. Lose it and the VMs may stay up while you have no way to manage them.

Kolla-Ansible ships [hot backups with Mariabackup](https://docs.openstack.org/kolla-ansible/latest/admin/mariadb-backup-and-restore.html). You turn it on with `enable_mariabackup: true` in `globals.yml`:

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode -t mariadb
kolla-ansible mariadb-backup -i /etc/kolla/multinode
```

Kolla does not schedule backups, so cron is on you. And the result stays in the `mariadb_backup` volume on one of the nodes: you have to move it off. Copy `/etc/kolla` too, with the inventory and `passwords.yml`, and treat it for what it is, a file with all the keys.

Restoring is manual, with the database stopped. Read the procedure beforehand, not on the day you need it.

## 2. Drain a node to work on it

First you tell the scheduler to send nothing new. Then you live-migrate the instances:

```bash
openstack compute service set --disable \
  --disable-reason "Maintenance" compute01 nova-compute

for vm in $(openstack server list --all-projects --host compute01 -f value -c ID); do
  openstack server migrate --live-migration $vm --wait
done

openstack server list --all-projects --host compute01
```

`--all-projects` is the detail that matters. Without it you only see your own project's instances, the list comes out empty and you reboot a node with other people's machines running. Stopped ones need a cold migration, confirmed with `openstack server migration confirm`.

Before you start, check the rest can hold what you are about to move. When done, `openstack compute service set --enable compute01 nova-compute`.

## 3. Upgrade

OpenStack releases every six months and every other release is [SLURP](https://releases.openstack.org/), which lets you skip the one in between. At a yearly pace you go SLURP to SLURP: 2024.1, 2025.1, 2026.1. Do not jump further than that.

Read the release notes and take the backup. Then:

```bash
pip install --upgrade git+https://opendev.org/openstack/kolla-ansible@stable/<release>
kolla-ansible install-deps

# merge globals.yml, inventory and new passwords (see below)

kolla-ansible pull -i /etc/kolla/multinode
kolla-ansible prechecks -i /etc/kolla/multinode
kolla-ansible upgrade -i /etc/kolla/multinode
```

On a SLURP jump you also need to bump `ansible-core`. And passwords for new services are added with `kolla-genpwd` on the new release's sample file and `kolla-mergepwd` to keep yours, [as the guide explains](https://docs.openstack.org/kolla-ansible/latest/user/operating-kolla.html). The same guide advises against `--limit` during upgrades.

Do not count on going back. Kolla-Ansible does not document downgrades, and the database will already have migrated. Your way out is the backup from step one. If you can, rehearse the upgrade on a test environment.

## Two things that look like tidying and are not

Scripts that delete "orphaned resources" in a loop are tempting. A port without an instance may be a load balancer's virtual IP, and an unassigned floating IP may be one somebody has reserved and written into DNS. List, look and delete by hand.

Same with passwords. Changing `database_password` in `passwords.yml` and running `reconfigure` is not enough: it [needs manual steps](https://docs.openstack.org/kolla-ansible/latest/admin/password-rotation.html) first.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Where to go next

If something fails, start with [common OpenStack problems](troubleshooting_openstack.md). Monitoring, alerts, capacity and the rest of the periodic tasks are on the [full day-2 operations page](https://docs.frikiteam.es/en/doc/openstack/day2/).
