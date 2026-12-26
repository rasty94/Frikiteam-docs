---
title: "Un servidor web en Podman sin root, que siga en pie cuando cierres la sesión"
description: "Del primer contenedor rootless a un servicio de systemd de usuario: qué cambia respecto a Docker, el puerto 80 y el detalle que apaga todo al salir."
updated: 2026-12-26
---

En muchos servidores con Docker, para lanzar contenedores basta con estar en el grupo `docker`. Es cómodo, y equivale a tener root sin contraseña: quien habla con el daemon puede montar el disco entero dentro de un contenedor.

Podman permite otra cosa. No hay daemon como root, y el contenedor corre con tu usuario y con ninguno de tus permisos de más. Vamos a dejar un nginx así, como servicio, y a tropezar en orden con lo que se tropieza.

## Qué es ese root de dentro

Dentro del contenedor el proceso puede creer que es root. Fuera, es tu usuario de siempre. Lo consigue un espacio de nombres de usuario del kernel, que necesita un rango de identificadores reservado para ti. Compruébalo:

```bash
grep "$USER" /etc/subuid /etc/subgid
```

Lo normal es ver algo como `tu_usuario:100000:65536` en cada fichero. Si no sale nada, asígnalo y dile a Podman que relea la configuración:

```bash
sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 "$USER"
podman system migrate
```

Antes de elegir el rango, mira que no lo esté usando otro usuario en esos mismos ficheros.

Esto tiene una consecuencia que despista la primera vez: los ficheros que el contenedor crea en un volumen pueden aparecer en el host con números raros por dueño. Para tocarlos, entra en el mismo espacio de nombres con `podman unshare`.

## El primer contenedor

Si vienes de Docker, los comandos son casi los mismos. La diferencia que antes aparece es el nombre de la imagen: escríbelo completo, porque Podman no da por hecho Docker Hub.

```bash
mkdir -p ~/datos
echo '<h1>hola</h1>' > ~/datos/index.html
podman run --rm -p 8080:80 \
  -v ~/datos:/usr/share/nginx/html:ro,Z \
  docker.io/library/nginx:alpine
```

Abre `http://localhost:8080`. Paras con `Ctrl+C`. La `Z` del volumen es para SELinux; en distribuciones sin él no estorba.

Si pruebas con `-p 80:80` falla. No es cosa de Podman: Linux reserva los puertos por debajo de 1024. Yo pondría delante un proxy inverso del sistema (Caddy o nginx) que escuche en 80 y 443 y reenvíe al 8080. Se puede bajar el umbral con `net.ipv4.ip_unprivileged_port_start`, pero eso vale para todos los usuarios de la máquina.

## Que sea un servicio

Aquí está lo mejor. Crea `~/.config/containers/systemd/miapp.container`:

```ini
[Unit]
Description=Mi aplicación

[Container]
Image=docker.io/library/nginx:alpine
PublishPort=8080:80
Volume=%h/datos:/usr/share/nginx/html:ro,Z

[Service]
Restart=always

[Install]
WantedBy=default.target
```

Esto es un fichero de [Quadlet](quadlets.md): Podman genera a partir de él la unidad de systemd.

```bash
systemctl --user daemon-reload
systemctl --user start miapp.service
systemctl --user status miapp.service
```

No busques el `enable`. La unidad se genera al vuelo y no se puede habilitar; el arranque automático ya lo pide la sección `[Install]`.

## El detalle que lo apaga todo

Cierras la sesión SSH, recargas la página y no hay nada. systemd para los servicios de un usuario cuando este se va. Se arregla una vez:

```bash
loginctl enable-linger "$USER"
```

Con eso tus servicios arrancan con la máquina y siguen vivos sin que estés dentro.

## Hasta dónde llega

Rootless reduce el daño de una fuga, no la impide: el kernel sigue siendo el mismo que el del host. Y hay cargas que no encajan, como las que necesitan montar un NFS o manipular la red del anfitrión. Para un servicio web, una base de datos o un proceso en segundo plano, sería mi punto de partida.

Si tu guía habla de `slirp4netns`, es anterior a [Podman 6.0, que lo eliminó](https://github.com/containers/podman/blob/main/RELEASE_NOTES.md) junto con el soporte de cgroups v1. Pasos contrastados con la documentación, sin probar en una máquina.

## Para seguir

Volúmenes, redes, actualizaciones con vuelta atrás y el paso desde Compose están en [Podman Quadlet](quadlets.md). El modelo de privilegios al completo, los pods y las limitaciones, en la [página de Podman rootless de la documentación](https://docs.frikiteam.es/doc/docker/podman_rootless/).
