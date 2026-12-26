---
title: "Kubernetes backup: what Git will not give you back"
description: "etcd snapshots for losing the cluster, Velero for losing a namespace, and the gaps a useless backup slips through."
updated: 2026-12-26
---

Someone runs `kubectl delete namespace` in the wrong context. You think it is fine, because everything is in Git, and Argo CD or your manifests will bring it back. The Deployments return. The database returns too, empty.

Git holds how the cluster is built. It does not hold the PostgreSQL tables, the Secrets you created by hand or what an operator generated on its own. And if you encrypt secrets with SOPS or Sealed Secrets, not the key that decrypts them either, which has to be safe outside the cluster.

That takes two tools, because there are two different disasters: losing the cluster and losing a piece of it.

## Losing the cluster: etcd snapshot

etcd stores the state of every object. On a kubeadm cluster, from a control plane node:

```bash
etcdctl \
  --endpoints=https://127.0.0.1:2379 \
  --cacert=/etc/kubernetes/pki/etcd/ca.crt \
  --cert=/etc/kubernetes/pki/etcd/server.crt \
  --key=/etc/kubernetes/pki/etcd/server.key \
  snapshot save /var/backups/etcd/etcd-$(date +%F).db
```

One node is enough, and the file has to leave it. Keep `/etc/kubernetes/pki` too. On k3s with embedded etcd it is `k3s etcd-snapshot save`, and you will also need the server token. On single-server k3s with SQLite that command [does not apply](https://docs.k3s.io/datastore/backup-restore).

Mind what this is: all or nothing. Restoring a snapshot takes the whole cluster back to that instant, on every member at once. It is no use for recovering one namespace. And it carries your Secrets inside, in the clear unless you enabled encryption at rest.

## Losing a piece: Velero

Velero talks to the Kubernetes API, stores the objects in S3 storage and restores whatever you ask for. That storage has to be outside the cluster you are protecting. With a credentials file in AWS format:

```bash
velero install \
  --provider aws \
  --plugins velero/velero-plugin-for-aws:v1.15.0 \
  --bucket velero-backups \
  --secret-file ./credentials-velero \
  --backup-location-config region=minio,s3ForcePathStyle=true,s3Url=https://s3.ejemplo.lan:9000 \
  --use-node-agent \
  --use-volume-snapshots=false
```

That plugin version is the one that [matches Velero 1.19](https://github.com/velero-io/velero-plugin-for-aws#compatibility). Many tutorials set up MinIO as the destination, but [its community repository is archived](https://github.com/minio/minio), so for something new I would look for another S3 storage that still gets patches.

Then, a daily backup that deletes itself after 30 days:

```bash
velero schedule create app-prod-diario \
  --schedule="0 3 * * *" \
  --include-namespaces app-prod \
  --default-volumes-to-fs-backup \
  --ttl 720h0m0s
```

`--default-volumes-to-fs-backup` is what puts the volume contents into the bucket. CSI snapshots are faster, but they stay in the same backend as the volume: if Ceph or NFS goes down, they go with it.

## Three gaps that do not warn you

First: Velero's file backup [does not support `hostPath` volumes](https://velero.io/docs/v1.19/file-system-backup/). The `local-path` provisioner shipped with k3s [creates `hostPath` by default](https://github.com/rancher/local-path-provisioner), so on a typical homelab you can have backups of everything except the data. Check with `velero backup describe --details` which volumes show up.

Second: that repository is encrypted with [a key that is the same in every Velero installation](https://velero.io/docs/v1.19/file-system-backup/). Whoever can read the bucket can read your database. Restrict access as if it were not encrypted.

Third: copying the files of a running database can give you an inconsistent set. For databases, also take a dump (`pg_dump`, `mysqldump`) or use the operator's own backup.

And one rule: a `PartiallyFailed` backup is a failed backup. What is missing tends to be exactly what you wanted.

## Restore before you need to

The cheap test is restoring the backup into another namespace:

```bash
velero restore create prueba \
  --from-backup app-prod-diario-<timestamp> \
  --namespace-mappings app-prod:app-prod-restore
```

Check the data is there and that no Ingress collides with production. The real test is on an empty cluster, pointing at the same bucket in read-only mode. That is where you find out whether the bucket credentials existed anywhere other than the cluster you just lost.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Where to go next

Before deciding where each copy goes, go over the [3-2-1 rule](strategy_321.md). etcd restore, k3s with S3 and consistency hooks are on the [full Kubernetes backup page](https://docs.frikiteam.es/en/doc/backups/kubernetes_backup/).
