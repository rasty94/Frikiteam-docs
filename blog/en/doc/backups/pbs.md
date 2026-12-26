---
title: "Proxmox Backup Server: VM backups that don't go down with the node"
description: "Set up PBS on a separate machine, connect it to Proxmox VE with minimal permissions, clean up properly and check that it restores."
updated: 2026-12-26
---

You back up your virtual machines with Proxmox's `vzdump` and every night it writes a whole file per machine, even if almost nothing changed inside. The disk fills up, you cut retention to three days, and the day you need last week's version it no longer exists.

Proxmox Backup Server solves that by splitting backups into chunks and storing each chunk once. After the first one, only what changed in a machine travels. It also verifies what it stores, can replicate to another server and lets you pull a single file out of a VM.

## Where to install it

On another machine. If PBS is a VM inside the node it protects, the day the node dies you lose the original and the backup at once. A mini PC or an old box with its own disk will do.

The easiest route is its ISO. On Debian 13 you can also add [the Proxmox repository](https://pbs.proxmox.com/docs/installation.html) and install `proxmox-backup-server`. The web interface is on port 8007.

For the disk, think SSD. PBS handles a huge number of small files, and on spinning disks verification and cleanup take forever. With ZFS:

```bash
zfs create tank/pbs
proxmox-backup-manager datastore create main /tank/pbs
```

## Don't let the node delete its backups

Don't connect Proxmox VE with `root`. If someone takes over the node, you don't want them taking the backups with it. Create a user, a token for it, and give them the `DatastoreBackup` role, which allows backing up and restoring their own but not deleting it:

```bash
proxmox-backup-manager user create pve-backup@pbs
proxmox-backup-manager user generate-token pve-backup@pbs pve
proxmox-backup-manager acl update /datastore/main DatastoreBackup --auth-id pve-backup@pbs
proxmox-backup-manager acl update /datastore/main DatastoreBackup --auth-id 'pve-backup@pbs!pve'
```

The token secret is shown only once, so copy it. Both permission lines are needed: a token can never do more than its user and, on top of that, needs its own.

In Proxmox VE, add the storage under Datacenter → Storage → Add → Proxmox Backup Server with the user `pve-backup@pbs!pve`, that secret, the `main` datastore and the certificate fingerprint, which you get on the PBS with `proxmox-backup-manager cert info`. Then a job under Datacenter → Backup.

In the same place you can enable client-side encryption. It is highly advisable if the PBS is outside your control, on one condition: keep the key outside both Proxmox and PBS. Without it, the backups can't be recovered.

## Cleaning up takes two steps

This is where the disk fills up for people who thought they had retention. *Prune* decides which backups are surplus and removes them from the list. The space is not freed until [garbage collection](https://pbs.proxmox.com/docs/maintenance.html) runs and deletes the chunks nobody uses any more.

Since the node has no permission to delete, both are scheduled on the PBS:

```bash
proxmox-backup-manager prune-job create diario --store main --schedule daily \
  --keep-daily 7 --keep-weekly 4 --keep-monthly 6
proxmox-backup-manager datastore update main --gc-schedule 'sun 05:00'
proxmox-backup-manager verify-job create semanal --store main --schedule 'sat 03:00'
```

If you already had retention set on the Proxmox VE job, remove it there. And don't be surprised if space doesn't drop right after cleaning: PBS keeps a safety margin before deleting a chunk.

The third line is verification. It reads back what is stored and flags the data the disk has silently corrupted.

## Restore one

Take a machine that doesn't matter and restore it from Proxmox VE with a new ID, so you don't overwrite the original. Start it without network, or you'll have two hosts with the same IP. If it boots and its data is there, you have a backup. From the same screen, *File Restore* gets you individual files without restoring anything else.

With this, everything is still under one roof. The next step is a second PBS somewhere else that *pulls* the backups with a sync job, so the main one holds no credentials to delete it.

Commands checked against the PBS 4 documentation, not run.

## Where to go next

The [full Proxmox Backup Server page](https://docs.frikiteam.es/en/doc/backups/pbs/) includes the sync job, the client for Linux servers and the error table. The general rule on how many copies and where is in [the 3-2-1 strategy](strategy_321.md), and for files outside Proxmox there is [restic and Borg](restic_borg.md).
