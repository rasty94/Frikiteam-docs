---
title: "Que tu contenedor vuelva solo después de reiniciar: Podman Quadlet"
description: "Un fichero .container, systemd al mando y los tres detalles que deciden si el servicio arranca, se recupera y se actualiza sin ti."
updated: 2026-12-26
---

El contenedor funciona perfectamente hasta que reinicias el servidor. Entonces no vuelve, o vuelve a medias, y descubres que lo tenías sostenido con un Compose, un `restart: always` y quizá una unit escrita a mano que llama a otra cosa que llama a Docker.

Si usas Podman hay una forma más limpia. Quadlet te deja describir el contenedor en un fichero y que systemd genere el servicio a partir de él. El contenedor pasa a ser un servicio más: lo arrancas con `systemctl`, sus logs están en `journalctl` y solo hay un supervisor.

## Un fichero y tres órdenes

Guarda esto como `~/.config/containers/systemd/whoami.container`:

```ini
[Unit]
Description=Servicio whoami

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

El nombre del servicio sale del nombre del fichero. `[Unit]`, `[Service]` e `[Install]` son de systemd de toda la vida; lo único nuevo es `[Container]`.

Aquí hay dos cosas que despistan. Cada vez que toques el fichero toca repetir `daemon-reload`, porque es en ese momento cuando se genera la unit. Y no puedes hacer `systemctl enable` sobre ella: el arranque automático ya lo pide la sección `[Install]`.

Si el `start` responde que la unit no existe, casi siempre hay un error en el fichero o está en otra carpeta. El generador te dice qué entiende, sin escribir nada:

```bash
/usr/lib/systemd/system-generators/podman-system-generator --user --dryrun
```

## El detalle que hace que arranque con la máquina

Los servicios de usuario viven mientras tienes sesión. En un servidor sin nadie conectado, `default.target` de tu usuario no llega a activarse al arrancar. Se arregla una vez:

```bash
loginctl enable-linger $USER
```

Si prefieres ejecutar como root, el fichero va en `/etc/containers/systemd/`, se maneja con `sudo systemctl` y el `WantedBy` es `multi-user.target`. Para un servicio de casa o una web me quedaría en rootless, y pasaría a root solo cuando algo lo exija. Cómo funciona ese modelo está en [Podman Rootless](podman_rootless.md).

## Datos que sobreviven

Un volumen es otro fichero, `appdata.volume`, con una sección `[Volume]` que puede estar vacía. En el contenedor lo nombras así:

```ini
[Container]
Image=docker.io/library/nginx:alpine
Volume=appdata.volume:/usr/share/nginx/html:Z
PublishPort=8080:80
```

Al referirte al fichero, Quadlet entiende además que el volumen tiene que existir antes que el contenedor. Con las redes (`.network`) pasa igual.

La `:Z` del final importa si tu distribución usa SELinux, como Fedora o RHEL. Sin ella verás un «Permission denied» aunque los permisos parezcan correctos. `:Z` reserva el contenido para ese contenedor y `:z` lo comparte.

## Vivo no es lo mismo que sano

`Restart=always` actúa cuando el proceso muere. Si se queda colgado, con el puerto abierto y sin contestar, no se entera. Para eso está el healthcheck:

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

`HealthOnFailure=kill` mata el contenedor enfermo y systemd lo levanta de nuevo. Existe también `restart`, pero la [documentación de Podman](https://docs.podman.io/en/latest/markdown/podman-run.1.html) aconseja `kill` o `stop` cuando manda systemd, para no tener dos políticas de reinicio.

`Notify=healthy` hace que el servicio no se dé por arrancado hasta que pase la comprobación, así que lo que dependa de él espera de verdad.

Antes de copiar ese `HealthCmd`, mira que la imagen tenga `curl`. Muchas imágenes mínimas no lo traen, la comprobación falla siempre y te queda un contenedor reiniciándose sin motivo aparente. Y mide cuánto tarda tu aplicación en arrancar: un `HealthStartPeriod` corto en una base de datos lenta produce el mismo bucle.

## Actualizar sin estar delante

Añade `AutoUpdate=registry` en `[Container]` y activa el temporizador:

```bash
systemctl --user enable --now podman-auto-update.timer
podman auto-update --dry-run
```

Si la imagen de esa etiqueta cambia en el registro, Podman la descarga y reinicia el servicio. Si el arranque falla, [vuelve a la imagen anterior](https://docs.podman.io/en/latest/markdown/podman-auto-update.1.html), y con `Notify=healthy` «falla» incluye no pasar el healthcheck.

Aquí elegiría con cuidado. Con una etiqueta fija como `1.4.2` no hay nada que actualizar, y con `latest` aceptas cualquier cambio a cualquier hora. Para lo de casa, una etiqueta de versión menor suele ser buen punto medio. Para lo que no puede caerse, actualiza tú.

Los ejemplos están contrastados con la documentación de Podman, sin una ejecución propia detrás: pruébalos primero en una máquina que puedas romper. Y no metas contraseñas en `Environment=`, porque se leen con `podman inspect`; usa `Secret=`.

## Para seguir

Si vienes de Compose, la [página de Quadlet en la documentación](https://docs.frikiteam.es/doc/docker/quadlets/) tiene la tabla de equivalencias, los pods, las dependencias entre servicios y la lista de fallos habituales.
