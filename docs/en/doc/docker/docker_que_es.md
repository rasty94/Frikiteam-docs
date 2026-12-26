---
title: "Docker: what it is and how it differs from a virtual machine"
description: "What Docker is and how it differs from a virtual machine: containers, images and why your application works the same on any machine."
tags: ['docker', 'containers', 'virtualization']
updated: 2026-12-26
difficulty: beginner
estimated_time: 3 min
category: Containers
status: published
last_reviewed: 2026-12-26
prerequisites: ["None"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Docker: what it is and how it differs from a virtual machine

## What is Docker?

Docker is software that lets us package and run applications inside what we call containers.

These containers include everything our application needs to work the same way on any machine: libraries, dependencies and configuration.

Some interesting features of Docker:

- Open Source
- Light and fast compared with virtual machines
- A large community and an ecosystem of ready-to-use images
- Compatible with most cloud services

## Practical example

Imagine we have a web application written in Python and want to deploy it in different environments (our laptop, a cloud server or even a Kubernetes cluster). Doing it by hand, we would probably have to install Python and specific dependencies, check versions, set environment variables… and all of that multiplied by every server. Sounds tedious, right? And then come the typical installation problems, version incompatibilities and wrong settings.

With Docker we can start a service such as Nginx to serve our website straight from the official image:

```bash
docker run --rm -d -p 80:80 --name web -v ~/site-content:/usr/share/nginx/html nginx
```

What does each option of this command do?

1. `docker run`: creates and runs a new container.
2. `--rm`: when you stop the container it is deleted, so stopped containers do not pile up on your machine.
3. `-d`: runs the container in the background (*detached*), without tying up the terminal with logs.
4. `-p 80:80`: maps port `80` on your machine to Nginx's port `80` inside the container, so opening `http://localhost:80` shows the website.
5. `--name web`: names the container `web`, so you can use `docker stop web` or `docker logs web` instead of a long ID.
6. `-v ~/site-content:/usr/share/nginx/html`: mounts your local `~/site-content` folder at `/usr/share/nginx/html` in the container, so Nginx serves those files.
7. `nginx`: the official Nginx image on Docker Hub.

## How does Docker differ from a virtual machine?

With traditional virtual machines we run several VMs on one physical server, but each guest operating system is independent and loads its own kernel, libraries and dependencies.

![Virtual machine architecture: physical hardware, host operating system, hypervisor and a full guest operating system per application](arquitectura-maquinas-virtuales.png)

With containers we can run several applications on the same server (physical or virtual) sharing the host's kernel. Because images work in layers, containers that share a base save disk space and memory, and deployment goes from minutes to seconds.

![Docker container architecture: physical hardware, host operating system, Docker Engine and applications sharing libraries and runtimes](arquitectura-contenedores.png)

![Visual comparison between Docker containers on a host and containers running inside virtual machines on a hypervisor](contenedores-en-host-y-en-vm.png)

## Where to go next

To go deeper into images, volumes, networks and Docker Compose, continue with the full guide to [Docker and containers](docker_base.md).

## References

- [What is a container](https://docs.docker.com/get-started/docker-overview/), in the Docker documentation
- [`docker run` options](https://docs.docker.com/reference/cli/docker/container/run/)
- [Official Nginx image](https://hub.docker.com/_/nginx)
