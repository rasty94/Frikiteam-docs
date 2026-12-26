---
title: "The 3-2-1 rule: check whether your backup would survive a bad day"
description: "What counts as a copy, why RAID and syncing are not enough, and how to build a copy nobody can delete and that you know how to restore."
updated: 2026-12-26
---

You have a USB disk hanging off the server and an `rsync` that takes everything to the NAS every night. It looks like you are covered. Now picture a power surge that takes out server and disk, or ransomware that encrypts a folder and lets `rsync` faithfully replicate it to the other side.

The 3-2-1 rule is there to find those single points of failure before they find you: three copies of the data, counting production, on two different media or failure domains, and one away from home.

## What does not count

A copy is something you can restore even if the original disappears, and that does not change when the original changes. By that measure several things fall away.

RAID or a ZFS mirror protects you from a dead disk. An `rm -rf` applies to all disks at once. A snapshot on the same pool is very handy for undoing, and it dies with the pool. Nextcloud, Dropbox or `rsync --delete` synchronise: if you delete something and take two days to notice, it is already deleted everywhere.

The difference is history. A backup knows what your files looked like last week.

## Away from home, and out of reach

A disk at a relative's house works, encrypted. So does a second backup server in another house, over [WireGuard](../linux/wireguard.md). Object storage is the most convenient, with a cost that shows up at restore time if the provider charges for downloads.

But distance is not enough. If the production server holds a key that can delete the remote copy, whoever gets into production deletes both. There are two ways out. Have the remote side pull the data, so production has no credentials on it. Or a destination that only allows adding, such as [`rest-server` in *append-only* mode](https://restic.readthedocs.io/en/stable/060_forget.html), an *object lock* or, simplest of all, a disconnected disk in a drawer.

## How much you can lose

Before picking a tool, decide per type of data how much you can lose and how long you can be without it. Family photos can take a day of loss; a database you use daily, maybe an hour. The first number sets how often you copy. The second, what you copy: if you need to be back in minutes, you want a VM image ready to boot, like those of [Proxmox Backup Server](pbs.md), not a pile of files on a system still to be reinstalled.

And do not back up what you can download again. Write down where to get it and save the disk for what cannot be replaced.

## A modest setup with restic

For files, [restic](restic_borg.md) encrypts and deduplicates. Retention fits in one line:

```bash
restic backup /srv/datos /etc
restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 6 --prune
```

`forget` needs delete permission. If the destination is *append-only*, run it from another trusted machine and with `--keep-within`, [for the reasons the documentation gives](https://restic.readthedocs.io/en/stable/060_forget.html) about compromised clients.

Run it from a systemd timer with `Persistent=true`, so it runs on boot if the machine was off at its time. And add an alert for absence. A backup that fails gets noticed; one that stopped running a month ago does not. It is enough for each successful run to ping [Uptime Kuma](../monitoring/uptime_kuma.md) and for it to alert when the ping does not arrive.

## The zero at the end

There is a stricter version, 3-2-1-1-0: one copy that cannot be modified and zero errors on verification. The second part is what hardly anyone does.

```bash
restic check --read-data-subset=1/10
restic restore latest --target /tmp/prueba --include /srv/datos/critico
```

The first line reads one tenth of the repository; changing the number each week [you end up reading all of it](https://restic.readthedocs.io/en/stable/045_working_with_repos.html). The second one actually restores. Do it once a month, compare with the original and time it: that is your real recovery time.

Keep the repository password in a password manager and on paper, away from the server. Without it, all of the above is unreadable bytes.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Where to go next

If yours is a cluster, [Kubernetes backup](kubernetes_backup.md) has traps of its own. The tables of what counts as a copy and the troubleshooting are on the [full 3-2-1 strategy page](https://docs.frikiteam.es/en/doc/backups/strategy_321/).
