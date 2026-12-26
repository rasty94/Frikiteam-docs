---
title: "A rootless Podman web server that stays up when you log out"
description: "From your first rootless container to a systemd user service: what changes compared with Docker, port 80 and the detail that shuts everything down when you leave."
updated: 2026-12-26
---

On many Docker servers, being in the `docker` group is all it takes to run containers. It is convenient, and it amounts to having root without a password: whoever talks to the daemon can mount the whole disk inside a container.

Podman allows something else. There is no daemon running as root, and the container runs as your user with none of the extra permissions. Let us leave an nginx running like that, as a service, and hit the usual snags in order.

## What that root inside is

Inside the container the process may believe it is root. Outside, it is your usual user. A kernel user namespace achieves this, and it needs a range of identifiers reserved for you. Check it:

```bash
grep "$USER" /etc/subuid /etc/subgid
```

You would normally see something like `your_user:100000:65536` in each file. If nothing shows up, assign it and tell Podman to reread the configuration:

```bash
sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 "$USER"
podman system migrate
```

Before picking the range, check that no other user in those same files is using it.

This has a consequence that is confusing the first time: files the container creates in a volume may show up on the host owned by odd numbers. To handle them, enter the same namespace with `podman unshare`.

## The first container

If you come from Docker, the commands are almost the same. The first difference you hit is the image name: write it in full, because Podman does not assume Docker Hub.

```bash
mkdir -p ~/datos
echo '<h1>hello</h1>' > ~/datos/index.html
podman run --rm -p 8080:80 \
  -v ~/datos:/usr/share/nginx/html:ro,Z \
  docker.io/library/nginx:alpine
```

Open `http://localhost:8080`. Stop it with `Ctrl+C`. The `Z` on the volume is for SELinux; on distributions without it, it does no harm.

If you try `-p 80:80` it fails. That is not Podman: Linux reserves ports below 1024. I would put a system reverse proxy (Caddy or nginx) in front, listening on 80 and 443 and forwarding to 8080. You can lower the threshold with `net.ipv4.ip_unprivileged_port_start`, but that applies to every user on the machine.

## Making it a service

This is the best part. Create `~/.config/containers/systemd/miapp.container`:

```ini
[Unit]
Description=My application

[Container]
Image=docker.io/library/nginx:alpine
PublishPort=8080:80
Volume=%h/datos:/usr/share/nginx/html:ro,Z

[Service]
Restart=always

[Install]
WantedBy=default.target
```

This is a [Quadlet](quadlets.md) file: Podman generates the systemd unit from it.

```bash
systemctl --user daemon-reload
systemctl --user start miapp.service
systemctl --user status miapp.service
```

Do not look for `enable`. The unit is generated on the fly and cannot be enabled; the `[Install]` section already asks for automatic startup.

## The detail that shuts it all down

You close the SSH session, reload the page and there is nothing. systemd stops a user's services when that user leaves. You fix it once:

```bash
loginctl enable-linger "$USER"
```

With that, your services start with the machine and stay alive without you being logged in.

## How far it goes

Rootless reduces the damage of an escape, it does not prevent it: the kernel is still the same as the host's. And some workloads do not fit, such as those that need to mount NFS or manipulate the host network. For a web service, a database or a background process, it would be my starting point.

If your guide talks about `slirp4netns`, it predates [Podman 6.0, which removed it](https://github.com/containers/podman/blob/main/RELEASE_NOTES.md) along with cgroups v1 support. These steps are checked against the documentation, but untested on a machine.

## Where to go next

Volumes, networks, updates with rollback and moving from Compose are in [Podman Quadlet](quadlets.md). The full privilege model, pods and limitations are on the [rootless Podman page of the documentation](https://docs.frikiteam.es/en/doc/docker/podman_rootless/).
