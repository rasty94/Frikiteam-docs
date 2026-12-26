---
title: "Admin commands worth a second look"
description: "What docker system prune really deletes, why Proxmox is not updated with apt upgrade and what to check before reloading, applying or creating something."
updated: 2026-12-26
---

You look up a command you rarely use, copy it and press Enter. It almost always does what you expected. These are some you should understand first, with the check I would put in front. They are verified against the documentation, untested on any particular machine.

## Cleaning up Docker

```bash
docker system df
docker system prune -a
```

The first one tells you how much space each thing takes. The second deletes stopped containers, unused networks, the build cache and [every image no container is using](https://docs.docker.com/reference/cli/docker/system/prune/), not only the dangling ones. The next time you start any of that it will have to be pulled or built again, and if the image was local and you no longer have the means to build it, it is gone. It leaves volumes alone unless you add `--volumes`.

## Updating Proxmox

```bash
apt update && apt full-upgrade
```

On any Debian you are used to `apt upgrade`. Not on Proxmox: [its documentation](https://pve.proxmox.com/wiki/System_Software_Updates) warns that it can leave packages partially upgraded or broken. Since `full-upgrade` can also remove packages, read the list it proposes before accepting.

## Reloading HAProxy

```bash
sudo haproxy -c -f /etc/haproxy/haproxy.cfg && sudo systemctl reload haproxy
```

The `-c` only validates the configuration. Chained with `&&`, the reload does not happen if there is an error.

To see the statistics through the socket, the path is whatever the `stats socket` line in your configuration says. On Debian and Ubuntu it is usually this one:

```bash
echo "show stat" | sudo socat stdio /run/haproxy/admin.sock
```

## Applying in Kubernetes and Terraform

Both let you see the change before making it.

```bash
kubectl diff -f deployment.yaml
kubectl apply -f deployment.yaml

terraform plan -out=cambios.tfplan
terraform apply cambios.tfplan
```

When you apply the plan file, Terraform runs exactly what you reviewed. It does not ask again, so the review is the one at `plan`.

## Two that don't do everything they seem to

`ansible all -m ping` does not send a network ping. It checks that Ansible [can log into each host and find a usable Python](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/ping_module.html). If it fails, the problem may be the SSH key or the interpreter even though the machine answers perfectly well.

```bash
ansible all -i inventory.ini -m ping
```

And `qm create` creates the definition of a VM, with no disk and no system:

```bash
qm create 100 --name myvm --memory 2048 --net0 virtio,bridge=vmbr0
```

You have to add the disk and the installation media before it is any use.

## Where to go next

The short lookup commands (routes, interfaces, logs, Ceph, OpenStack) are in the [quick recipes of the documentation](https://docs.frikiteam.es/en/doc/recipes/). If what you want is to understand Docker from the start, begin with [Docker Base](docker/docker_base.md).
