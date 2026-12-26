---
title: "Make your script come back on its own after a reboot, with systemd"
description: "From tmux or nohup to a service that starts, restarts when it fails and leaves logs. With timers instead of cron and basic sandboxing."
updated: 2026-12-26
---

You launched the script inside a `tmux`, or with a `nohup` that worked "for now". One day the server reboots, the script does not come back and nobody notices until someone asks why there have been no backups for three weeks. When you investigate there are no logs and no exit code.

systemd is already supervising everything else running on that machine. Bringing your script into that loop costs one text file. The examples have been checked against the documentation, not tested on a machine.

## The minimal file

Create `/etc/systemd/system/mi-servicio.service`:

```ini
[Unit]
Description=My service
After=network.target
StartLimitIntervalSec=300
StartLimitBurst=5

[Service]
User=mi_usuario
ExecStart=/usr/bin/python3 /home/mi_usuario/script.py
Restart=on-failure
RestartSec=5

[Install]
WantedBy=multi-user.target
```

And get it going:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now mi-servicio
systemctl status mi-servicio
```

`enable` registers it for the next boot and `--now` starts it right away. Every time you edit the file you have to repeat `daemon-reload`, because systemd does not reread it by itself.

Two stumbles explain most "it works by hand but not as a service" cases. `ExecStart` does not go through a shell: there is no `~`, no pipes and not your `PATH`, so use absolute paths. And the program has to stay in the foreground. If it sends itself to the background, systemd will consider it finished.

## Restart, but with a brake

You will see many examples with `Restart=always`. I would use `on-failure`, which respects a clean exit and only retries when something went wrong. The two `StartLimit` lines prevent the other extreme: a broken service restarting forever. After five starts in five minutes, systemd leaves it as `failed`. Fix the cause and unblock it with `sudo systemctl reset-failed mi-servicio`.

## Logs come for free

Everything the script writes to standard output ends up in the journal:

```bash
journalctl -u mi-servicio -f
journalctl -u mi-servicio -b -p err
```

The first follows live; the second shows only errors since the last boot. Depending on the distribution, the journal may be lost on reboot. If `/var/log/journal/` does not exist, create it and restart `systemd-journald`.

## If it is a task and not a service

For something that runs and finishes, such as a nightly backup, the service takes `Type=oneshot`, no `[Install]`, and next to it goes a timer with the same name:

```ini
# /etc/systemd/system/backup.timer
[Unit]
Description=Nightly backup

[Timer]
OnCalendar=*-*-* 03:00:00
Persistent=true
RandomizedDelaySec=300

[Install]
WantedBy=timers.target
```

You enable the timer, not the service: `sudo systemctl enable --now backup.timer`. Compared with cron you gain two things that matter at home. `Persistent=true` catches up on the run if the machine was off at three, and every execution is in the journal with its result. You can launch it by hand with `sudo systemctl start backup.service` and see when the next one is due with `systemctl list-timers`.

## Taking permissions away

With the service working, it is worth cutting down what it can touch. These lines go in `[Service]`:

```ini
NoNewPrivileges=true
PrivateTmp=true
ProtectSystem=strict
ProtectHome=true
StateDirectory=mi-servicio
```

`ProtectSystem=strict` makes the filesystem read-only, which is why it breaks the most things. `StateDirectory=` creates `/var/lib/mi-servicio` so it has somewhere to write. Watch out for `ProtectHome=true` with the example above: the script lives in `/home`, so move it to `/opt` first or it will not start. `systemd-analyze security mi-servicio` tells you what else is exposed.

If a package installed the program and you want to change something, do not edit its file in `/usr/lib`, because the next upgrade overwrites it. `sudo systemctl edit name` creates a separate add-on where you write only what changes.

## Going further

- [The full systemd page](https://docs.frikiteam.es/en/doc/linux/systemd/): dependencies, boot order, drop-ins and a troubleshooting table.
- [Podman Quadlet](../docker/quadlets.md), the same for containers.
