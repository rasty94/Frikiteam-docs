---
title: "Connect OpenStack to Ceph without ending up copying whole disks"
description: "Pools, cephx users and the files Kolla-Ansible expects for an external Ceph, with the check that tells you whether instances are really cloned."
updated: 2026-12-26
---

You have OpenStack deployed with Kolla-Ansible and a separate Ceph cluster, and you want images, volumes and instance disks to live in Ceph. The point of joining them is that a new instance doesn't copy the image: it creates a clone that points to it and only stores what changes.

You can have everything working without getting that. Instances boot, but each one downloads and rewrites the whole image, and no error warns you. It's almost always a permission, a Glance option or the image format.

## On Ceph: four pools and three users

I start from a healthy cluster (`ceph -s` showing `HEALTH_OK`) on a [supported release](https://docs.ceph.com/en/latest/releases/). Each pool has to be initialised for RBD before use, and I leave the PG count to the autoscaler:

```bash
for p in images volumes vms backups; do
  ceph osd pool create $p
  rbd pool init $p
done
```

The users are the ones proposed in the [Ceph guide for OpenStack](https://docs.ceph.com/en/latest/rbd/rbd-openstack/):

```bash
ceph auth get-or-create client.glance mon 'profile rbd' \
  osd 'profile rbd pool=images' mgr 'profile rbd pool=images'

ceph auth get-or-create client.cinder mon 'profile rbd' \
  osd 'profile rbd pool=volumes, profile rbd pool=vms, profile rbd-read-only pool=images' \
  mgr 'profile rbd pool=volumes, profile rbd pool=vms'

ceph auth get-or-create client.cinder-backup mon 'profile rbd' \
  osd 'profile rbd pool=backups' mgr 'profile rbd pool=backups'
```

Look at `profile rbd-read-only pool=images` on the `cinder` user. Nova will use that same user, and without read access to `images` it can't clone from there.

## On Kolla: put each file where it looks for it

With an external Ceph, Kolla neither installs nor manages it: it only needs to know it exists and to have the configuration and keys. Three lines in `globals.yml` are enough, because the user and pool names above are its defaults:

```yaml
# /etc/kolla/globals.yml
glance_backend_ceph: "yes"
cinder_backend_ceph: "yes"
nova_backend_ceph: "yes"
```

The keys are exported with `ceph auth get client.glance -o ceph.client.glance.keyring` (same for the others) and go on the deployment node in [this layout](https://docs.openstack.org/kolla-ansible/latest/reference/storage/external-ceph-guide.html):

```text
/etc/kolla/config/
  glance.conf
  glance/ceph.conf
  glance/ceph.client.glance.keyring
  cinder/ceph.conf
  cinder/cinder-volume/ceph.client.cinder.keyring
  cinder/cinder-backup/ceph.client.cinder.keyring
  cinder/cinder-backup/ceph.client.cinder-backup.keyring
  nova/ceph.conf
  nova/ceph.client.cinder.keyring
```

There's a silly snag with `ceph.conf`: the one produced by `ceph config generate-minimal-conf` has tabs at the start of its lines and Kolla's INI parser chokes on them. Strip them when you copy it. And if your inventory has no node in the `[storage]` group, add the ones that will run `cinder-volume` and `cinder-backup`.

For Glance to tell the others where each image lives inside Ceph, you need this:

```ini
# /etc/kolla/config/glance.conf
[DEFAULT]
show_image_direct_url = True
```

That option exposes the internal location of images through the API. The Kolla guide warns it can be a risk if Glance also uses backends other than Ceph.

```bash
kolla-ansible -i /etc/kolla/multinode prechecks
kolla-ansible -i /etc/kolla/multinode reconfigure --tags glance,cinder,nova
```

## The check that matters

The image has to be uploaded in raw format. Ceph [advises against booting machines from qcow2](https://docs.ceph.com/en/latest/rbd/rbd-openstack/): the image uploads without complaint, but it can't be cloned the way you need.

```bash
# A test image already downloaded (CirrOS)
qemu-img convert -f qcow2 -O raw cirros-0.6.2-x86_64-disk.img cirros.raw
openstack image create cirros-raw --file cirros.raw \
  --disk-format raw --container-format bare

# Create an instance from the image
openstack server create --flavor m1.small --image cirros-raw \
  --network demo-net prueba

# On a Ceph node
rbd ls vms
rbd info vms/<UUID>_disk
```

In the `rbd info` output look for a `parent:` line pointing to the `images` pool. If it's there, the instance is a clone and everything fits. If it isn't, check in this order the image format, `show_image_direct_url` and the permissions with `ceph auth get client.cinder`.

Run the same test by creating a volume from the image and looking in `volumes`. And before calling the platform good, back up a volume and restore it: nothing else exercises the `cinder-backup` user.

Not tested on a real environment: the commands are checked against the Ceph and Kolla-Ansible guides.

## Keep going

- [OpenStack and Ceph integration in the docs](https://docs.frikiteam.es/en/doc/openstack/openstack_ceph_integration/), with CRUSH rules, pool quotas and per-service troubleshooting
- [Troubleshooting a Ceph cluster](../storage/ceph/troubleshooting_ceph.md), for when `ceph -s` stops saying `HEALTH_OK`
