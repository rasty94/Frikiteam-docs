---
title: "Your container starts first time. Now take away what it does not need"
description: "Unprivileged user, read-only filesystem, no capabilities, limits and no exposed ports: a hardened Compose file step by step."
updated: 2026-12-26
---

You bring up a service with `docker run -p 8080:80`, it answers and you move on. That container probably runs as root, can write wherever it likes, has no memory limit and listens on every interface of the machine. If someone finds a flaw in the application, they find all of that in place.

Docker ships like this so that things start. Closing it takes a few lines.

## First, who is in charge of the host

The Docker daemon runs as root, and whoever can talk to it can ask it to mount the host's disk:

```bash
docker run -it -v /:/host alpine chroot /host sh
```

It is not a bug, it is a feature. That is why belonging to the `docker` group is equivalent to passwordless `sudo`, and mounting `/var/run/docker.sock` inside a container [gives it that same power](https://docs.docker.com/engine/security/). Mounting it `:ro` does not fix it. Check both before fine-tuning anything else.

## A Compose file with the doors shut

For a service of your own listening on a high port, this is the starting point:

```yaml
services:
  app:
    image: myregistry/myimage:1.0
    user: "10001:10001"
    read_only: true
    tmpfs:
      - /tmp:rw,noexec,nosuid,size=64m
    cap_drop: [ALL]
    security_opt: ["no-new-privileges:true"]
    mem_limit: 512m
    memswap_limit: 512m
    pids_limit: 200
    ports:
      - "127.0.0.1:8080:8080"
```

`user` keeps the process from being root; use numbers, and better still if the image already sets its own `USER`. `read_only` stops an attacker from dropping a binary or modifying the application, and the `tmpfs` opens only the gap that is needed. `cap_drop` removes the individual privileges Docker grants by default. `no-new-privileges` prevents getting them back through a `setuid` binary.

Limits are security too: without them, a runaway process takes the host's memory and drags the other containers down. The 512 MB are an example. Measure what yours consumes and leave headroom.

## When it does not start

With some of that, it will fail the first time. That is information.

`Read-only file system` means the application writes to a directory you had not foreseen: add a `tmpfs`, or a volume if the data must survive. A `Permission denied` on a volume usually means user 10001 does not own the host folder. An exit with code 137 usually means it ran out of memory.

Official images designed to start as root, such as nginx, will not cope with `cap_drop: [ALL]` unless you give something back: they need `CHOWN`, `SETUID`, `SETGID` and `NET_BIND_SERVICE`. Add what is missing, one by one. What I would not do is get out of trouble with `--privileged` or `seccomp=unconfined`, which remove the whole barrier.

## The port you thought was closed

`-p 8080:80` publishes on `0.0.0.0`. On a machine with a public IP, that is the Internet. And Docker writes its own network rules, so [`ufw` may say the port is denied while it stays open](https://docs.docker.com/engine/network/packet-filtering-firewalls/).

Publish on `127.0.0.1` and let a reverse proxy be the only thing exposed. A database used only by another container does not need to publish anything: on the same Compose network they find each other by name. Check it from another machine.

## What goes inside the image

A secret in an `ENV`, in an `ARG` or in a file copied and deleted later stays in the image. For the build, BuildKit mounts it without storing it:

```bash
docker build --secret id=npmrc,src=$HOME/.npmrc -t myimage:1.0 .
```

The `Dockerfile` consumes it with `RUN --mount=type=secret`. If you already published an image with a key in it, rebuilding is not enough: rotate the key.

And scan what you push. This fails the pipeline if there is anything high or critical with a patch available:

```bash
trivy image --severity CRITICAL,HIGH --ignore-unfixed --exit-code 1 myimage:1.0
```

Pin the Trivy version you use. In March 2026 [malicious versions were published](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) with stolen credentials, and a CI pulling `latest` would have picked them up.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Where to go next

The [full Docker security page](https://docs.frikiteam.es/en/doc/docker/docker_security/) covers seccomp, AppArmor, minimal images and signing. If you would rather remove the root daemon altogether, look at [Podman rootless](podman_rootless.md); and to isolate the kernel further, [gVisor and Kata](docker_runtime_security.md).
