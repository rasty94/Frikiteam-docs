---
title: "If your server can delete its backups, so can the attacker"
description: "How to take delete permission away from production with borg, restic and S3 Object Lock, and how to check that the copies really restore"
updated: 2026-12-26
---

Every night a cron job runs restic or borg and sends the copy somewhere else. It has worked for months. Now imagine someone manages to run code on that server: they read the file with the repository credentials, delete everything and then encrypt the disk. The copy was "elsewhere", but the keys were inside.

The fix fits in one sentence: the production server must not be able to destroy its own backups. Encryption, the first thing that comes to mind, does not help here. restic always encrypts and borg does with `repokey` or `keyfile`, but an encrypted repository deletes just as well.

## Take delete permission away

If you use borg over SSH, the restriction goes on the backup server, in the `authorized_keys` entry for the client key:

```text
command="borg serve --append-only --restrict-to-path /srv/backups/web01",restrict ssh-ed25519 AAAAC3Nza... web01-backup
```

The client can add, and its deletions are recorded without being applied. There is important small print: as soon as you run `borg prune` or `borg compact` on the server, outside that mode, [pending deletions become permanent](https://borgbackup.readthedocs.io/en/stable/usage/notes.html). If an attacker marked everything as deleted and your cleanup cron runs over it, you finished the job for them. Check that the archives are still there before cleaning up.

The restic client has no such mode. The server provides it, with [rest-server and `--append-only`](https://github.com/restic/rest-server), or the storage does. On S3 it is an IAM policy that allows reading and writing, allows deleting only the files under `locks/` (restic creates and removes them on every run) and denies every other deletion, as well as changing versioning and Object Lock. The whole policy is on the [full page](https://docs.frikiteam.es/en/doc/cybersecurity/backup_seguro/).

## And stop whoever has permissions too

Against a stolen administrator account, the storage itself has to refuse. That is [Object Lock](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) in compliance mode: during the retention period nobody deletes that object version, not even the account root user.

```bash
aws s3api create-bucket \
  --bucket immutable-backups-acme \
  --region eu-west-1 \
  --create-bucket-configuration LocationConstraint=eu-west-1 \
  --object-lock-enabled-for-bucket

aws s3api put-object-lock-configuration \
  --bucket immutable-backups-acme \
  --object-lock-configuration '{"ObjectLockEnabled":"Enabled",
    "Rule":{"DefaultRetention":{"Mode":"COMPLIANCE","Days":1}}}'
```

I set `Days: 1` on purpose. In compliance mode you cannot shorten the period or delete earlier, and you pay for the storage until it expires, so one extra zero is a long bill. Try one day on a test bucket and raise it afterwards.

Cleaning up old copies now runs from another machine, with another identity. And if you can choose, better that the backup server reaches into production and pulls the data: that way production holds no repository credential at all.

## Restore, or you do not know whether you have a backup

`restic check` looks at the repository structure; with `--read-data` it also reads all the data. Neither tells you your application will start with what is inside. For that you have to restore:

```bash
restic -r "$RESTIC_REPOSITORY" restore latest \
  --target /tmp/verify \
  --include /etc/nginx/nginx.conf
```

I would run two exercises. A small automated one every week, recovering a few known files and checking that the latest snapshot is recent. If you keep a PostgreSQL dump, read all of it with `pg_restore -f /dev/null dump.dump`: `--list` only shows the table of contents, and a cut-off file can pass.

The other one, every quarter: bring the application up on a clean machine without touching the original. That is where you find what was not in the copy, the order things have to start in and whether anyone knows where the passphrase is. Time it, because that is your real RTO. Anything else is a guess.

And watch for silence. A script that fails tells you; a cron job that stopped running says nothing. Have the verification call a monitoring service when it finishes well, and raise the alarm if that call does not arrive.

## The passphrase

Without it the repository is random bytes, and there is no support line to call. Keep it in a secrets manager that does not live on the same server, and also on paper or offline media, with at least two people who know how to get to it. In restic you can [add a second key](https://restic.readthedocs.io/) with `restic key add` for that custody. In borg, export the key with `borg key export`.

One decision is left that people make looking at the disk and should make looking at the calendar: how long you keep copies. If someone gets in in January and you find out in March, with 30 days of retention all your copies already contain what they left behind. Keep more than it would take you to notice, and try any new policy with `--dry-run` before applying it.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Keep going

- [The full guide: IAM policy, verification script and checklist](https://docs.frikiteam.es/en/doc/cybersecurity/backup_seguro/)
- [How to use restic and borg](../backups/restic_borg.md)
- [The 3-2-1 rule](../backups/strategy_321.md)
