---
title: "SnapMirror in ONTAP: replicating is easy, the delicate part is going back"
description: "Set up a replica between two clusters, activate the destination in a disaster and return without losing what was written in the meantime."
updated: 2026-12-26
---

You have hourly snapshots on the array and sleep soundly, until someone asks what happens if what you lose is the array. Or the whole datacenter. Snapshots live in the same place as the data.

SnapMirror copies a volume to another cluster and, after the first time, only sends what has changed. Setting it up takes a while. The trouble usually shows up the day you have to use the copy and, above all, the day you have to come back.

## Introducing the clusters

Each node needs an `intercluster` LIF that can reach the ones on the other side, with TCP ports 10000, 11104 and 11105 open. Then you peer the clusters and, inside them, the SVMs:

```text
# On the source cluster (asks for a passphrase)
cluster peer create -peer-addrs 10.20.0.11,10.20.0.12 -ipspace Default

# On the destination cluster, with the same passphrase
cluster peer create -peer-addrs 10.10.0.11,10.10.0.12 -ipspace Default

# On the destination
vserver peer create -vserver svm_dr -peer-vserver svm_prod -peer-cluster cluster_origen -applications snapmirror

# On the source
vserver peer accept -vserver svm_prod -peer-vserver svm_dr
```

## Creating the replica

The destination volume is of type `DP`, read-only, and at least as large as the original. All of this runs on the destination cluster:

```text
volume create -vserver svm_dr -volume vol_datos_dr -aggregate aggr1_dr -size 500GB -type DP

snapmirror create -source-path svm_prod:vol_datos -destination-path svm_dr:vol_datos_dr -type XDP -policy MirrorAndVault -schedule hourly

snapmirror initialize -destination-path svm_dr:vol_datos_dr

snapmirror show
```

I pick `MirrorAndVault` when there's only a second cluster: it keeps an up-to-date replica for disasters and also retains the daily and weekly snapshots. For that, the `snapmirror-label` values in the source snapshot policy have to match those in the SnapMirror policy. If they don't, replication carries on without complaint and the history isn't kept.

Now, before you need them, leave the export policies, igroups and data LIFs created in `svm_dr`. It's the difference between mounting a volume and designing permissions with everything down.

## The day of the disaster

The destination becomes read-write by breaking the relationship:

```text
# Only if the source is still alive (drill or planned shutdown)
snapmirror update -destination-path svm_dr:vol_datos_dr

snapmirror quiesce -destination-path svm_dr:vol_datos_dr
snapmirror break -destination-path svm_dr:vol_datos_dr

# Publish over NFS
volume mount -vserver svm_dr -volume vol_datos_dr -junction-path /vol_datos
volume modify -vserver svm_dr -volume vol_datos_dr -policy pol_proxmox_dr
```

With iSCSI, instead of mounting, you map the LUN to the igroup of the contingency hypervisors.

## Going back

The source has come back to life with its pre-incident data. The temptation is to start up against it. If you do, everything written at the destination during the outage is left behind.

First you have to bring it over, by reversing the direction of replication. With clients stopped on the source and working only against `svm_dr`, on the source cluster:

```text
snapmirror create -source-path svm_dr:vol_datos_dr -destination-path svm_prod:vol_datos -type XDP -policy MirrorAndVault
snapmirror resync -destination-path svm_prod:vol_datos
```

> `resync` rolls the receiving volume back to the latest common snapshot. Anything written to `vol_datos` after that snapshot and never replicated is lost. If the source may hold data you need, copy it elsewhere before running it.

The resync only transfers changes, but it needs that common snapshot. If someone deleted it by hand, you have to copy the whole volume again. Same if the source has been rebuilt from scratch.

When `vol_datos` is up to date, you pick a cutover window. Stop the applications at the destination and, on the source cluster, do the last pass and activate it:

```text
snapmirror update -destination-path svm_prod:vol_datos
snapmirror quiesce -destination-path svm_prod:vol_datos
snapmirror break -destination-path svm_prod:vol_datos
```

You can now serve from the source. What's left is restoring protection, in this order:

```text
# On the source cluster: delete the reverse relationship
snapmirror delete -destination-path svm_prod:vol_datos

# On the destination cluster: release it and rebuild the original
snapmirror release -destination-path svm_prod:vol_datos
snapmirror resync -destination-path svm_dr:vol_datos_dr
```

That's the order of [NetApp's procedure](https://docs.netapp.com/us-en/ontap/data-protection/reactivate-original-source-volume-task.html). Finish with a `snapmirror show` and don't close the incident until you see the original relationship as `Snapmirrored`.

## Rehearse without risking the replica

A drill with `break` on the real relationship leaves the destination writable, and the resync discards whatever you wrote during the test. To rehearse starting the applications, a FlexClone of the destination is handier, as it doesn't touch replication. Practise the way back with a test volume, all of it, until you don't have to look up which command goes on which cluster.

While you're at it, check `Lag Time` in `snapmirror show`. A relationship can be `Idle`, without errors, and be hours behind.

SnapMirror doesn't replace backups: a mistaken administrator or an attacker with access to both clusters can take out both.

The commands were checked against the ONTAP documentation, without running them on an array.

## Further reading

The [SnapMirror page in the documentation](https://docs.frikiteam.es/en/doc/storage/netapp/snapmirror_dr/) has the policy table and the common failures table. To watch the lag without checking by hand, continue with [Ansible and Harvest on ONTAP](automation_monitoring.md). What SnapMirror doesn't cover is in the [3-2-1 strategy](../../backups/strategy_321.md).
