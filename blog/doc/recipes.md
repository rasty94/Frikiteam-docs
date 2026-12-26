---
title: "Comandos de administración que conviene mirar dos veces"
description: "Qué borra de verdad docker system prune, por qué Proxmox no se actualiza con apt upgrade y qué comprobar antes de recargar, aplicar o crear algo."
updated: 2026-12-26
---

Buscas un comando que usas poco, lo copias y le das a Enter. Casi siempre hace lo que esperabas. Estos son de los que conviene entender antes, con la comprobación que yo pondría delante. Están contrastados con la documentación, sin probar en una máquina concreta.

## Limpiar Docker

```bash
docker system df
docker system prune -a
```

El primero te dice cuánto ocupa cada cosa. El segundo borra los contenedores parados, las redes sin uso, la caché de compilación y [todas las imágenes que ningún contenedor esté usando](https://docs.docker.com/reference/cli/docker/system/prune/), no solo las huérfanas. La próxima vez que arranques algo de eso habrá que descargarlo o construirlo otra vez, y si la imagen era local y ya no tienes cómo construirla, se ha ido. Los volúmenes no los toca salvo que añadas `--volumes`.

## Actualizar Proxmox

```bash
apt update && apt full-upgrade
```

En un Debian cualquiera tienes la costumbre de `apt upgrade`. En Proxmox no: [su documentación](https://pve.proxmox.com/wiki/System_Software_Updates) avisa de que puede dejar los paquetes a medio actualizar o rotos. Como `full-upgrade` también puede desinstalar, lee la lista que propone antes de aceptar.

## Recargar HAProxy

```bash
sudo haproxy -c -f /etc/haproxy/haproxy.cfg && sudo systemctl reload haproxy
```

El `-c` solo valida la configuración. Encadenado con `&&`, la recarga no ocurre si hay un error.

Para ver las estadísticas por el socket, la ruta es la que ponga la línea `stats socket` de tu configuración. En Debian y Ubuntu suele ser esta:

```bash
echo "show stat" | sudo socat stdio /run/haproxy/admin.sock
```

## Aplicar en Kubernetes y Terraform

Los dos te dejan ver el cambio antes de hacerlo.

```bash
kubectl diff -f deployment.yaml
kubectl apply -f deployment.yaml

terraform plan -out=cambios.tfplan
terraform apply cambios.tfplan
```

Al aplicar el fichero del plan, Terraform ejecuta exactamente lo que revisaste. No te vuelve a preguntar, así que la revisión es la de `plan`.

## Dos que no hacen todo lo que parece

`ansible all -m ping` no manda un ping de red. Comprueba que Ansible [puede entrar en cada host y encontrar un Python utilizable](https://docs.ansible.com/projects/ansible/latest/collections/ansible/builtin/ping_module.html). Si falla, el problema puede ser la clave SSH o el intérprete aunque la máquina responda perfectamente.

```bash
ansible all -i inventory.ini -m ping
```

Y `qm create` crea la definición de una VM, sin disco ni sistema:

```bash
qm create 100 --name myvm --memory 2048 --net0 virtio,bridge=vmbr0
```

Hay que añadirle el disco y el medio de instalación antes de que sirva para algo.

## Para seguir

Los comandos cortos de consulta (rutas, interfaces, logs, Ceph, OpenStack) están en las [recetas rápidas de la documentación](https://docs.frikiteam.es/doc/recipes/). Si lo que quieres es entender Docker desde el principio, empieza por [Docker Base](docker/docker_base.md).
