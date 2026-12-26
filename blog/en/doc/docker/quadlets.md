---
title: "Get your container back after a reboot with Podman Quadlet"
description: "One .container file, systemd in charge, and the three details that decide whether the service starts, recovers and updates without you."
updated: 2026-12-26
---

The container works perfectly until you reboot the server. Then it does not come back, or comes back halfway, and you find out it was held up by a Compose file, a `restart: always` and maybe a hand-written unit calling something that calls Docker.

If you use Podman there is a cleaner way. Quadlet lets you describe the container in a file and has systemd generate the service from it. The container becomes just another service: you start it with `systemctl`, its logs are in `journalctl` and there is only one supervisor.

## One file and three commands

Save this as `~/.config/containers/systemd/whoami.container`:

```ini
[Unit]
Description=whoami service

[Container]
Image=docker.io/traefik/whoami:latest
PublishPort=8080:80

[Service]
Restart=always

[Install]
WantedBy=default.target
```

```bash
systemctl --user daemon-reload
systemctl --user start whoami.service
systemctl --user status whoami.service
```

The service name comes from the file name. `[Unit]`, `[Service]` and `[Install]` are plain old systemd; the only new thing is `[Container]`.

Two things catch people out here. Every time you touch the file you have to run `daemon-reload` again, because that is when the unit gets generated. And you cannot `systemctl enable` it: the `[Install]` section already asks for automatic startup.

If `start` says the unit does not exist, there is almost always a mistake in the file or it is in another folder. The generator shows you what it understands, without writing anything:

```bash
/usr/lib/systemd/system-generators/podman-system-generator --user --dryrun
```

## The detail that makes it start with the machine

User services live as long as you have a session. On a server with nobody logged in, your user's `default.target` is never activated at boot. You fix it once:

```bash
loginctl enable-linger $USER
```

If you would rather run as root, the file goes in `/etc/containers/systemd/`, you manage it with `sudo systemctl` and `WantedBy` is `multi-user.target`. For a home service or a website I would stay rootless, and move to root only when something demands it. How that model works is covered in [Podman Rootless](podman_rootless.md).

## Data that survives

A volume is another file, `appdata.volume`, with a `[Volume]` section that can be empty. In the container you name it like this:

```ini
[Container]
Image=docker.io/library/nginx:alpine
Volume=appdata.volume:/usr/share/nginx/html:Z
PublishPort=8080:80
```

By referring to the file, Quadlet also understands that the volume has to exist before the container. Networks (`.network`) work the same way.

The trailing `:Z` matters if your distribution uses SELinux, like Fedora or RHEL. Without it you will see "Permission denied" even though the permissions look right. `:Z` keeps the content private to that container and `:z` shares it.

## Alive is not the same as healthy

`Restart=always` acts when the process dies. If it hangs, with the port open and no replies, it never notices. That is what the healthcheck is for:

```ini
[Container]
HealthCmd=curl -fsS http://localhost/ || exit 1
HealthInterval=30s
HealthRetries=3
HealthStartPeriod=10s
HealthOnFailure=kill
Notify=healthy

[Service]
Restart=always
```

`HealthOnFailure=kill` kills the sick container and systemd brings it up again. There is also `restart`, but the [Podman documentation](https://docs.podman.io/en/latest/markdown/podman-run.1.html) advises `kill` or `stop` when systemd is in charge, so you do not end up with two restart policies.

`Notify=healthy` means the service is not considered started until the check passes, so whatever depends on it really waits.

Before copying that `HealthCmd`, make sure the image has `curl`. Many minimal images do not, the check always fails and you get a container restarting for no apparent reason. And measure how long your application takes to start: a short `HealthStartPeriod` on a slow database produces the same loop.

## Updating while you are away

Add `AutoUpdate=registry` under `[Container]` and enable the timer:

```bash
systemctl --user enable --now podman-auto-update.timer
podman auto-update --dry-run
```

If the image behind that tag changes in the registry, Podman pulls it and restarts the service. If startup fails, [it goes back to the previous image](https://docs.podman.io/en/latest/markdown/podman-auto-update.1.html), and with `Notify=healthy` "fails" includes not passing the healthcheck.

This is where I would choose carefully. With a fixed tag like `1.4.2` there is nothing to update, and with `latest` you accept any change at any hour. For things at home, a minor version tag is usually a good middle ground. For anything that must not go down, update it yourself.

The examples are checked against the Podman documentation, with no run of our own behind them: try them first on a machine you can afford to break. And keep passwords out of `Environment=`, because `podman inspect` shows them; use `Secret=`.

## Where to go next

If you are coming from Compose, the [Quadlet page in the documentation](https://docs.frikiteam.es/en/doc/docker/quadlets/) has the equivalence table, pods, dependencies between services and the list of common failures.
