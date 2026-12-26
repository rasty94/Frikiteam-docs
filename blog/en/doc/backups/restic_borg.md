---
title: "Restic backups you can actually restore when the day comes"
description: "From the nightly rsync to encrypted, versioned, off-machine backups: repository, retention, systemd and the test restore."
updated: 2026-12-26
---

You delete a folder by accident on a Tuesday and notice on Friday. You go to the NAS, relaxed, and the folder isn't there either: the nightly `rsync` copied the deletion as diligently as everything else.

A copy that only mirrors yesterday's state is not much use. What you want is to go back to last week, to have what you store encrypted, and to know it can be read. For files on a Linux box, [restic](https://restic.readthedocs.io/) and [Borg](https://borgbackup.readthedocs.io/) do this well.

## Which of the two

Both split files into chunks, store each chunk once, encrypt, and keep every backup as an independent snapshot. Thirty daily backups don't take thirty times the space.

I would start with restic. It is a single binary, the target only needs SFTP, and it also speaks S3. Borg makes sense if the target is a Linux server of yours where you can install `borg`, and you want to tune compression. From here on it's restic.

## The repository

The place where the backups live is called a repository, and it has to be on another machine. Put its details in a file only root can read, with `chmod 600`:

```bash
# /root/.restic-env
RESTIC_REPOSITORY=sftp:backup@nas.lan:/srv/restic/servidor-web
RESTIC_PASSWORD_FILE=/root/.restic-pass
```

There is no `export` on purpose, because systemd will read the same file and it only understands `KEY=value`. In your shell you load it like this:

```bash
set -a; . /root/.restic-env; set +a
restic init
```

Before going on, copy that password into your password manager. If it goes down with the machine, the backups stay encrypted forever and there is no way back.

## The first backup

```bash
restic backup /etc /home /srv/app \
    --one-file-system \
    --exclude='/home/*/.cache' \
    --exclude=node_modules
```

`--one-file-system` keeps a forgotten mount, such as an NFS share, out of the backup.

Watch how it ends. If it returns [exit code 3](https://restic.readthedocs.io/en/stable/075_scripting.html), the snapshot was created but some file could not be read. It is the silliest way to go months without backing up a directory.

With databases, don't copy the files while they are live. Take a dump and let restic run the command, so a backup is not accepted if the dump fails:

```bash
restic backup --stdin-filename mi_base.dump \
    --stdin-from-command -- pg_dump -Fc -Z 0 mi_base
```

The `-Z 0` turns off `pg_dump` compression: compressed, every dump looks entirely new and deduplication is lost. Restic already compresses. This needs restic 0.17 or later, and the user running it must be able to connect to the database.

## Make it run by itself

A systemd timer leaves the log in the journal and, with `Persistent=true`, catches up if the machine was off at that hour.

```ini
# /etc/systemd/system/restic-backup.service
[Unit]
Description=Restic backup
After=network-online.target
Wants=network-online.target

[Service]
Type=oneshot
EnvironmentFile=/root/.restic-env
ExecStart=/usr/bin/restic backup /etc /home /srv/app --one-file-system --exclude=/home/*/.cache --exclude=node_modules
ExecStart=/usr/bin/restic forget --keep-daily 7 --keep-weekly 4 --keep-monthly 12 --prune
```

```ini
# /etc/systemd/system/restic-backup.timer
[Unit]
Description=Daily restic backup

[Timer]
OnCalendar=*-*-* 03:00:00
Persistent=true

[Install]
WantedBy=timers.target
```

```bash
systemctl daemon-reload
systemctl enable --now restic-backup.timer
systemctl start restic-backup.service
journalctl -u restic-backup.service -n 50
```

The second `ExecStart` line is the retention: seven daily, four weekly and twelve monthly. Without it the target fills up without warning. Before leaving it in place, run that `forget` by hand with `--dry-run` and see what it would delete. Both units are untested on a machine; that is what the `systemctl start` is for.

Keep one limit in mind. With SFTP, whoever gets into your server can delete the backups too. If that worries you, and with ransomware around it should, look at [`rest-server`](https://github.com/restic/rest-server) with `--append-only`: the client can add snapshots but not delete them, and retention runs from the other side.

## Now restore

```bash
restic snapshots
restic restore latest --target /tmp/restore --include /etc
```

Open a couple of files and compare them with the originals. Until you have done this you don't know whether you have a backup. Repeat it now and then, and add a periodic check that reads actual data:

```bash
restic check --read-data-subset=5%
```

Plain `check` reviews the repository structure. With that option it also downloads a portion and confirms that it decrypts correctly.

## Where to go next

The [full restic and Borg page](https://docs.frikiteam.es/en/doc/backups/restic_borg/) covers the Borg commands, S3 and the usual errors. To decide how many copies and where, see [the 3-2-1 strategy](strategy_321.md). If what you back up are Proxmox virtual machines, the tool is [Proxmox Backup Server](pbs.md).
