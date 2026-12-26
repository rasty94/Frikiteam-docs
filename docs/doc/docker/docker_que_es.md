---
title: "Docker: qué es y en qué se diferencia de una máquina virtual"
description: "Qué es Docker y en qué se diferencia de una máquina virtual: contenedores, imágenes y por qué tu aplicación funciona igual en cualquier máquina."
tags: ['docker', 'containers', 'virtualization']
updated: 2026-12-26
difficulty: beginner
estimated_time: 3 min
category: Contenedores
status: published
last_reviewed: 2026-12-26
prerequisites: ["Ninguno"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Docker: qué es y en qué se diferencia de una máquina virtual

## ¿Qué es Docker?

Docker es un software que nos permite empaquetar y ejecutar aplicaciones dentro de lo que llamamos contenedores.

Estos contenedores incluyen todo lo necesario para que nuestra aplicación funcione de la misma forma en cualquier máquina: librerías, dependencias y configuraciones.

Algunas características interesantes de Docker son:

- Open Source
- Ligero y rápido comparado con máquinas virtuales
- Gran comunidad y ecosistema de imágenes listas para usar
- Compatible con la mayoría de servicios cloud

## Ejemplo práctico

Imaginad que tenemos una aplicación web desarrollada en Python y queremos desplegarla en diferentes entornos (nuestro portátil, un servidor en la nube o incluso en un clúster de Kubernetes). Si lo hacemos a mano, probablemente tengamos que instalar Python, dependencias específicas, asegurarnos de las versiones, configurar variables de entorno… y todo esto multiplicado por cada servidor. Suena tedioso, ¿verdad? Y aparte aparecen los problemas típicos de instalación, incompatibilidades de versiones y configuraciones erróneas.

Con Docker podemos levantar un servicio como Nginx para servir nuestra web partiendo directamente de la imagen oficial:

```bash
docker run --rm -d -p 80:80 --name web -v ~/site-content:/usr/share/nginx/html nginx
```

¿Qué hace cada opción de este comando?

1. `docker run`: crea y ejecuta un nuevo contenedor.
2. `--rm`: cuando pares el contenedor, se borrará solo, evitando acumular contenedores parados en tu máquina.
3. `-d`: ejecuta el contenedor en segundo plano (*detached*), sin bloquear la terminal con los logs.
4. `-p 80:80`: mapea el puerto `80` de tu equipo al puerto `80` interno de Nginx dentro del contenedor, de modo que al abrir `http://localhost:80` verás la web.
5. `--name web`: asigna el nombre `web` al contenedor para poder usar `docker stop web` o `docker logs web` en lugar de un ID largo.
6. `-v ~/site-content:/usr/share/nginx/html`: monta tu carpeta local `~/site-content` dentro de `/usr/share/nginx/html` en el contenedor para que Nginx sirva esos ficheros.
7. `nginx`: indica la imagen oficial de Nginx en Docker Hub.

## ¿En qué se diferencia Docker de una máquina virtual?

En una máquina virtual tradicional lanzamos múltiples VMs sobre un servidor físico, pero cada sistema operativo huésped es independiente y carga su propio kernel, librerías y dependencias para funcionar.

![Arquitectura de máquinas virtuales: hardware físico, sistema operativo host, hipervisor y un sistema operativo huésped completo por cada aplicación](arquitectura-maquinas-virtuales.png)

Con contenedores podemos correr múltiples aplicaciones sobre un mismo servidor (físico o virtual) compartiendo el kernel del host. Al trabajar por capas (*layers*), varios contenedores que comparten base ahorran espacio y memoria, y el despliegue pasa de minutos a segundos.

![Arquitectura de contenedores Docker: hardware físico, sistema operativo host, Docker Engine y aplicaciones compartiendo bibliotecas y runtimes](arquitectura-contenedores.png)

![Comparación visual entre contenedores Docker sobre un host y contenedores ejecutándose dentro de máquinas virtuales sobre un hipervisor](contenedores-en-host-y-en-vm.png)

## Por dónde seguir

Si quieres profundizar en imágenes, volúmenes, redes y Docker Compose, sigue con la guía completa de [Docker y contenedores](docker_base.md).

## Referencias

- [Qué es un contenedor](https://docs.docker.com/get-started/docker-overview/), en la documentación de Docker
- [Opciones de `docker run`](https://docs.docker.com/reference/cli/docker/container/run/)
- [Imagen oficial de Nginx](https://hub.docker.com/_/nginx)
