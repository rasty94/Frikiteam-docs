---
title: "A FlashArray without orphan volumes: hosts, snapshots and Ansible"
description: "How to keep a Pure Storage array, now Everpure, in order so you know who owns each volume, what gets copied and what is unprotected."
updated: 2027-01-01
---

You open the array console and there is a two-terabyte volume called `test2`, connected to a host nobody recognizes any more. Can it be deleted? Nobody knows, so it stays, snapshots and all.

Hardware does not fix that. Creating things the same way every time, with names that explain what they are for, does.

First, a rename you are going to run into: Pure Storage [is now called Everpure](https://www.everpuredata.com/), and its Ansible collection moved from `purestorage.flasharray` to [`everpure.flasharray`](https://github.com/Everpure-Ansible/FlashArray-Collection/blob/master/CHANGELOG.rst). If you have playbooks with the old name, it is deprecated and you should change it.

## Four objects

A volume is a thin disk with a name and a size. A host is the list of identifiers (IQN, WWN or NQN) of a machine that consumes storage. A host group gathers several hosts that share volumes, such as the nodes of a cluster. And a protection group bundles volumes with their snapshot schedule and, if you like, a replication target.

The rule that saves the most trouble: in a cluster, connect volumes to the host group and not to each host. Adding a node becomes adding it to the group, and they all see each volume with the same LUN number.

## Let a playbook create it

Created by hand, each volume comes out however whoever is on duty feels like. With Ansible it is written down who is who. You need the collection and the Python SDK:

```bash
ansible-galaxy collection install everpure.flasharray
pip install py-pure-client
```

```yaml
# provision.yml
- hosts: localhost
  gather_facts: false
  vars:
    fa: &fa
      fa_url: flasharray.lab.example
      api_token: REPLACE_WITH_YOUR_TOKEN
  tasks:
    - name: Volume for the database
      everpure.flasharray.purefa_volume:
        <<: *fa
        name: db-prod
        size: 2T

    - name: Host with its initiator and the volume presented
      everpure.flasharray.purefa_host:
        <<: *fa
        name: esx01
        iqn:
          - iqn.2026-01.lab.example:esx01
        volume: db-prod
```

Protect the token with `ansible-vault` before the file reaches Git. And keep in mind that the `iqn` list is the complete list: the [module](https://docs.ansible.com/projects/ansible/latest/collections/everpure/flasharray/purefa_host_module.html) adjusts the host to match it, so it removes the ones that are not there.

On the host side, configure multipath with the policy the vendor recommends for your system. Without it you will see every LUN repeated, once per path.

## The capacity you see is not the capacity you use

Volumes are thin and the array deduplicates and compresses. A 2 TiB volume does not take up 2 TiB, which is why you can promise more space than you have. The number to watch is free physical space.

How much it shrinks depends on the data. Virtual machines that look alike reduce a lot; anything that arrives already compressed or encrypted, hardly at all. If you encrypt inside the guest, you lose much of that advantage, so decide before you size. And enable `discard` or schedule `fstrim`, because without it the array never learns what you deleted.

## Snapshots that protect you from something

Creating a snapshot costs almost nothing. Before an upgrade you can take one and clone it to test:

<!-- sin-validar: fragment that uses the *fa alias defined in an earlier block -->
```yaml
    # more tasks for the same playbook
    - name: Snapshot before upgrading
      everpure.flasharray.purefa_snap:
        <<: *fa
        name: db-prod
        suffix: pre-upgrade

    - name: Clone of the snapshot for testing
      everpure.flasharray.purefa_snap:
        <<: *fa
        name: db-prod
        suffix: pre-upgrade
        target: db-test
        state: copy
```

That snapshot holds the disk as if you had pulled the plug. For a database, warn it first or use its own backup mode.

For recurring work, use protection groups and forget about cron. Make one per workload, because database retention has nothing to do with that of an ISO volume, and give them names like `pg-prod` or `k8s-dev`.

And the thing not to forget: a snapshot on the same array disappears with the array. You need replication to another one or a copy elsewhere. Synchronous or near-synchronous replication options depend on the model, the license and the Purity version, so confirm them before you design anything on top.

## If the consumer is Kubernetes

Here the cluster asks for the volumes, through the Portworx CSI driver (PX-CSI). With the driver installed, a StorageClass for block volumes [looks like this](https://docs.portworx.com/portworx-csi/reference/storage-class):

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: pure-block
provisioner: pxd.portworx.com
parameters:
  backend: pure_block
volumeBindingMode: WaitForFirstConsumer
allowVolumeExpansion: true
reclaimPolicy: Retain
```

If you come from the old Pure Service Orchestrator, `provisioner: pure-csi` is no longer the right one. `Retain` means deleting a PVC by mistake does not delete the data. It also means someone has to clean up leftover volumes, or you are back to your `test2`.

Compare the examples with the documentation for your versions before using them.

## Keep going

- [The full FlashArray guide](https://docs.frikiteam.es/en/doc/storage/pure_storage/pure_storage_base/), with replication, monitoring and troubleshooting
- [The 3-2-1 strategy](../../backups/strategy_321.md), for what the array does not cover
