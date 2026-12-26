---
title: "Tu contenedor arranca a la primera. Ahora quítale lo que no necesita"
description: "Usuario sin privilegios, disco de solo lectura, sin capabilities, con límites y sin puertos al aire: un Compose endurecido paso a paso."
updated: 2026-12-26
---

Levantas un servicio con `docker run -p 8080:80`, responde y pasas a otra cosa. Ese contenedor probablemente corre como root, puede escribir donde quiera, no tiene límite de memoria y atiende en todas las interfaces de la máquina. Si alguien encuentra un fallo en la aplicación, se encuentra todo eso puesto.

Docker viene así para que las cosas arranquen. Cerrarlo cuesta unas pocas líneas.

## Antes que nada, quién manda en el host

El daemon de Docker corre como root, y quien puede hablar con él puede pedirle que monte el disco del host:

```bash
docker run -it -v /:/host alpine chroot /host sh
```

No es un fallo, es una función. Por eso pertenecer al grupo `docker` equivale a tener `sudo` sin contraseña, y montar `/var/run/docker.sock` dentro de un contenedor [le da ese mismo poder](https://docs.docker.com/engine/security/). Montarlo en `:ro` no lo arregla. Revisa ambas cosas antes de afinar nada más.

## Un Compose con las puertas cerradas

Para un servicio propio que escucha en un puerto alto, este es el punto de partida:

```yaml
services:
  app:
    image: miregistro/miimagen:1.0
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

`user` evita que el proceso sea root; usa números, y mejor aún si la imagen ya trae su `USER`. `read_only` impide que un atacante deje un binario o modifique la aplicación, y el `tmpfs` abre solo el hueco que hace falta. `cap_drop` retira los privilegios sueltos que Docker concede por defecto. `no-new-privileges` impide recuperarlos con un binario `setuid`.

Los límites también son seguridad: sin ellos, un proceso desbocado se lleva la memoria del host y arrastra a los demás contenedores. Los 512 MB son un ejemplo. Mide lo que consume el tuyo y deja margen.

## Cuando no arranque

Con algo de eso, a la primera fallará. Eso es información.

`Read-only file system` significa que la aplicación escribe en un directorio que no habías previsto: añade un `tmpfs`, o un volumen si el dato tiene que sobrevivir. Un `Permission denied` en un volumen suele ser que el usuario 10001 no es dueño de la carpeta del host. Una salida con código 137 suele indicar que se quedó sin memoria.

Las imágenes oficiales pensadas para arrancar como root, como la de nginx, no aguantan `cap_drop: [ALL]` sin devolverles algo: necesitan `CHOWN`, `SETUID`, `SETGID` y `NET_BIND_SERVICE`. Añade lo que falte, una a una. Lo que no haría es salir del paso con `--privileged` o `seccomp=unconfined`, que quitan la barrera entera.

## El puerto que creías cerrado

`-p 8080:80` publica en `0.0.0.0`. En una máquina con IP pública, eso es Internet. Y Docker escribe sus propias reglas de red, de modo que [`ufw` puede decir que el puerto está denegado y seguir abierto](https://docs.docker.com/engine/network/packet-filtering-firewalls/).

Publica en `127.0.0.1` y deja que un proxy inverso sea lo único expuesto. Una base de datos que solo usa otro contenedor no necesita publicar nada: en la misma red de Compose se encuentran por nombre. Compruébalo desde otra máquina.

## Lo que va dentro de la imagen

Un secreto en un `ENV`, en un `ARG` o en un fichero copiado y borrado después se queda en la imagen. Para el build, BuildKit lo monta sin guardarlo:

```bash
docker build --secret id=npmrc,src=$HOME/.npmrc -t miimagen:1.0 .
```

El `Dockerfile` lo consume con `RUN --mount=type=secret`. Si ya publicaste una imagen con una clave, reconstruirla no basta: cambia la clave.

Y escanea lo que subes. Esto falla el pipeline si hay algo alto o crítico con parche disponible:

```bash
trivy image --severity CRITICAL,HIGH --ignore-unfixed --exit-code 1 miimagen:1.0
```

Fija la versión de Trivy que uses. En marzo de 2026 se [publicaron versiones maliciosas](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) con credenciales robadas, y un CI que tiraba de `latest` se las habría llevado.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

La [página completa de seguridad en Docker](https://docs.frikiteam.es/doc/docker/docker_security/) cubre seccomp, AppArmor, imágenes mínimas y firma. Si prefieres quitar de en medio el daemon con root, mira [Podman rootless](podman_rootless.md); y para aislar más el kernel, [gVisor y Kata](docker_runtime_security.md).
