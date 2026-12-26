---
title: "You created the volume on the NetApp and the client cannot see it"
description: "In ONTAP, creating a volume does not publish it. Junction path, export policy and LIF: what each one is and in what order to check them when the NFS mount fails."
updated: 2026-12-26
---

You create the volume, go to the Linux server, run `mount` and get `access denied`, or it just hangs. On a home NAS you would be done. In ONTAP there are still things missing, and each lives somewhere else.

The idea that puts it all in order: clients do not talk to the array or to a node, they talk to an **SVM** (`vserver` in the CLI), a virtual file server with its own volumes, protocols and addresses. Those addresses are the **LIFs**, logical interfaces that in NAS can move between nodes without the IP changing.

For a volume to be visible over NFS three things have to be true: it hangs from the SVM's tree, a policy lets that client in, and there is a LIF to reach.

## The whole path

These commands have not been tested on an array; they follow the [CLI reference](https://docs.netapp.com/us-en/ontap-cli/) and are worth checking against the help (`?`) of your version. You run them over SSH against cluster management:

```text
volume create -vserver svm1 -volume vol_datos -aggregate aggr1_nodo1 -size 500GB -junction-path /vol_datos
vserver export-policy create -vserver svm1 -policyname pol_proxmox
vserver export-policy rule create -vserver svm1 -policyname pol_proxmox -clientmatch 10.0.10.0/24 -protocol nfs -rorule sys -rwrule sys -superuser sys
volume modify -vserver svm1 -volume vol_datos -policy pol_proxmox
```

The **junction path** (`/vol_datos`) is the volume's position in the tree. Without it the volume exists and takes up space, but there is no path to mount.

The **export policy** plays the role of `/etc/exports`. A policy with no rules lets nobody through. And `-superuser sys` is the equivalent of `no_root_squash`: give it to your hypervisors and whoever really needs it, never to `0.0.0.0/0`.

On the client:

```bash
sudo mount -t nfs -o vers=4.1 10.0.10.50:/vol_datos /mnt/netapp
```

The IP is that of a data LIF of `svm1`, not the management one.

## If it still will not mount

I would go from the network inwards.

```text
network interface show -vserver svm1
vserver nfs show -vserver svm1
volume show -vserver svm1 -volume vol_datos -fields junction-path,policy
vserver export-policy check-access -vserver svm1 -volume vol_datos -client-ip 10.0.10.21 -authentication-method sys -protocol nfs4 -access-type read-write
```

The first says whether the LIF is up and on which port; the second, which NFS versions the SVM speaks (if you ask for `vers=4.1` and it is not enabled, there is no mount). The [last one](https://docs.netapp.com/us-en/ontap-cli/vserver-export-policy-check-access.html) simulates access from a specific IP and shows which rule applies at each step of the path, the SVM root included. It is the one that saves the most time: the volume's policy may be fine and the root's may be blocking the way.

If it mounts but files show up as `nobody`, access already works and what is failing is user translation: in NFSv4 the ID domain has to match on client and SVM.

## A detail for after maintenance

When a node reboots, its NAS LIFs migrate to the partner and everything keeps working, with more latency because traffic takes a detour. `network interface show -is-home false` lists them and `network interface revert *` sends them back.

With iSCSI the logic changes: LIFs do not migrate, the client uses several paths with multipath, and instead of an export policy there is an *igroup* with the hosts' IQNs and a LUN mapping.

## Where to go next

- [NetApp ONTAP: basic guide](https://docs.frikiteam.es/en/doc/storage/netapp/netapp_base/), with SMB, iSCSI, QoS and Trident
- [Volumes with Ansible and alerts with Harvest](automation_monitoring.md), so you do not repeat this by hand
