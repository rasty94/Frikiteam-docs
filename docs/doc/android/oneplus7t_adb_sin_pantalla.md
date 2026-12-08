---
title: "ADB sin pantalla en LineageOS: parchear product y system_ext"
description: "Cómo dejar ADB abierto desde el primer arranque en un OnePlus 7T con LineageOS 24.0 sin tocar la pantalla: extraer product y system_ext del zip, modificarlas en un contenedor Docker y grabarlas desde fastbootd. Con los scripts completos."
keywords: "adb sin pantalla, ro.adb.secure, adb_keys, lineageos 24.0, hotdogb, oneplus 7t, product.img, system_ext.img, payload.bin, payload-dumper, fastbootd, particiones dinámicas, selinux"
tags: ['linux', 'docker', 'troubleshooting']
updated: 2026-12-08
difficulty: advanced
estimated_time: 36 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "Bootloader desbloqueado y LineageOS ya instalado"
  - "Docker, `adb` y `fastboot` en el ordenador"
  - "Haber leído el recorrido completo del OnePlus 7T"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# ADB sin pantalla en LineageOS: parchear product y system_ext

## El problema

Un Android recién instalado, o con `/data` recién borrado, arranca con la depuración USB apagada. Para encenderla hay que pasar el asistente de bienvenida, abrir los ajustes y, al conectar el cable, aceptar un diálogo en el propio móvil. Todo eso se hace mirando y tocando la pantalla.

En un móvil con la pantalla rota no se puede. Y en este OnePlus 7T, con LineageOS 24.0, tampoco hay salida de vídeo por USB-C que lo salve, como cuento en [el recorrido completo](oneplus7t_servidor_domestico.md).

La solución es que el sistema arranque ya con ADB abierto. Eso no es un ajuste: vive en particiones de solo lectura, así que hay que sacarlas del zip de LineageOS, cambiarlas y grabar las cambiadas. Esta página explica qué se cambia, por qué funciona y con qué scripts.

!!! info "Qué está probado y qué no"
    Los scripts de esta página se ejecutaron de nuevo el 08/12/2026 sobre `lineage-24.0-20261204-nightly-hotdogb-signed.zip`. Las salidas y las cifras que aparecen son de esa ejecución, y el contenido de las imágenes se revisó montándolas.

    El grabado y el arranque se han hecho una vez, en un único OnePlus 7T europeo (HD1903, `hotdogb`). Los comandos de `fastboot` de [Grabar las imágenes](#grabar-las-imagenes) son los que documenta AOSP: las notas del proyecto no guardan los literales que se usaron y no se han repetido para escribir esta página.

!!! warning "Esto abre el móvil a cualquiera con un cable"
    Con `ro.adb.secure=0`, quien conecte un cable USB tiene una shell sin que nadie acepte nada. Tiene sentido en un móvil sin datos que vive enchufado en casa. No lo hagas en uno que salga a la calle.

## 📋 Tabla de Contenidos

- [Qué decide si ADB pide permiso](#que-decide-si-adb-pide-permiso)
- [Qué se cambia](#que-se-cambia)
- [El entorno: un contenedor con cuatro herramientas](#el-entorno-un-contenedor-con-cuatro-herramientas)
- [Los ficheros de entrada](#los-ficheros-de-entrada)
- [La partición product](#la-particion-product)
- [La partición system_ext](#la-particion-system_ext)
- [Regenerarlo todo de una vez](#regenerarlo-todo-de-una-vez)
- [Grabar las imágenes](#grabar-las-imagenes)
- [Comprobar el resultado](#comprobar-el-resultado)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Qué decide si ADB pide permiso

`adbd`, el servicio de ADB del móvil, exige autorización salvo que la propiedad `ro.adb.secure` valga 0. Pero no la obedece siempre: según el código de AOSP, solo la lee si la compilación es depurable (`ro.debuggable=1`) o si el bootloader está desbloqueado (`ro.boot.verifiedbootstate=orange`). En cualquier otro caso pide autorización, diga lo que diga la propiedad.

Esto es lo que trae la compilación, mirado dentro de las imágenes extraídas:

| Dónde | Qué hay |
|---|---|
| `/system/build.prop` | `ro.build.type=userdebug`, `ro.secure=1` y `ro.debuggable=0`. No define `ro.adb.secure` |
| `/system_ext/etc/build.prop` | `ro.adb.secure=1`, en la línea 60 |
| `/product/etc/build.prop` | No define `ro.adb.secure`, ni el modo de USB, ni nada del asistente |
| `/adb_keys`, en la raíz de `system` | Un enlace simbólico a `/product/etc/security/adb_keys`, que no existe: `product` no trae el directorio `etc/security` |

De ahí salen tres conclusiones:

- La compilación no es depurable, así que lo que permite poner `ro.adb.secure=0` es el **bootloader desbloqueado**. Con el bootloader bloqueado este parche no serviría.
- El valor que hay que cambiar está en **system_ext**.
- Las claves autorizadas de fábrica se leen de `/adb_keys`, que apunta a **product**. Ahí se puede dejar la clave pública del ordenador.

Queda una pregunta: por qué arranca un sistema con las particiones modificadas. Cada imagen lleva al final un árbol de hashes de Android Verified Boot (la imagen de `product` ocupa 2 546 724 864 bytes y su sistema de ficheros solo 2 506 457 088; el resto es ese árbol y su pie, que empieza por `AVBf`). Al cambiar un fichero, el árbol deja de cuadrar. No importa porque, al instalar LineageOS, `vbmeta` se grabó con `--disable-verity --disable-verification`, y esa comprobación está apagada.

!!! danger "No pongas ro.debuggable=1 en system"
    Parece el atajo obvio. En esta compilación de Android 17 provoca un bucle de arranque. `ro.debuggable=1` solo va en el recovery, que es otra imagen y se explica en [Recovery con ADB root](oneplus7t_recovery_adb_root.md).

## Qué se cambia

| Partición | Cambio | Para qué |
|---|---|---|
| **product** | En `etc/build.prop` se añaden `persist.sys.usb.config=mtp,adb`, `ro.setupwizard.mode=DISABLED` y `ro.adb.secure=0` | USB con ADB desde el arranque y sin asistente de bienvenida |
| **product** | Fichero nuevo `etc/security/adb_keys`, con la clave pública del ordenador | Que `/adb_keys` apunte a algo. Con `ro.adb.secure=0` no llega a consultarse |
| **product** | Fichero nuevo `etc/init/init.adb_headless.rc`: al terminar el arranque fuerza `sys.usb.configfs=1` y el modo `adb` | Con `/data` limpio el USB arrancaba solo como MTP, sin ADB |
| **system_ext** | En `etc/build.prop`, `ro.adb.secure=1` pasa a `ro.adb.secure=0` | Es donde la compilación lo define |

Sobre el último: según el código de `init`, `product` se carga después de `system_ext` y su valor debería ganar. Las notas del proyecto dicen que con el cambio solo en `product` no bastó, y no está comprobado por qué. Con las dos particiones cambiadas la duda deja de importar.

## El entorno: un contenedor con cuatro herramientas

Todo se hace dentro de un contenedor, así que en el ordenador solo hacen falta Docker, `adb` y `fastboot`. Las cuatro herramientas que trabajan son `payload-dumper` (saca particiones del `payload.bin`), `e2fsprogs` (comprueba el ext4), `lz4` y `cpio` (para el recovery).

```dockerfile
FROM ubuntu:24.04

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates \
    cpio \
    curl \
    e2fsprogs \
    erofs-utils \
    file \
    lz4 \
    python3 \
    python3-pip \
    unzip \
    xz-utils \
    && rm -rf /var/lib/apt/lists/*

# payload-dumper (Python) para extraer particiones de payload.bin en cualquier arquitectura
RUN pip3 install --no-cache-dir --break-system-packages payload-dumper

WORKDIR /workspace
```

La imagen ocupa 274 MB. En la ejecución de esta página llevaba `payload_dumper` 0.3.0, `e2fsprogs` 1.47.0, `lz4` 1.9.4, `cpio` 2.15 y Python 3.12.3, sobre Docker 29.10.1 en un Mac con procesador ARM.

Los scripts esperan esta estructura:

```text
oneplus7t/
├── base/      # el zip de LineageOS y recovery.img
├── mods/      # adb_keys y build.prop.append
├── scripts/   # el Dockerfile y los scripts
├── work/      # particiones extraídas (temporal)
└── out/       # imágenes modificadas, listas para grabar
```

!!! note "Solo sirve si las imágenes son ext4 normales"
    En esta compilación `product` y `system_ext` son ext4 sin bloques compartidos, y por eso se pueden montar en escritura. Si tu ROM las trae en EROFS o en ext4 deduplicado, montar y editar no funciona y hay que reconstruir la imagen entera.

## Los ficheros de entrada

Son dos, en `mods/`:

- `adb_keys`: una copia de `~/.android/adbkey.pub`, la clave pública que `adb` genera en el ordenador la primera vez que se usa.
- `build.prop.append`: las propiedades que se añaden a `product`.

```properties
# Parches headless para /product/etc/build.prop
persist.sys.usb.config=mtp,adb
ro.setupwizard.mode=DISABLED
ro.adb.secure=0
```

## La partición product

El script hace cinco cosas: extrae `product.img` del zip, trabaja sobre una copia, la monta en escritura dentro de un contenedor con privilegios, mete los tres cambios y comprueba el sistema de ficheros.

```bash
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ZIP_PATH="$ROOT_DIR/base/lineage-24.0-20261204-nightly-hotdogb-signed.zip"

if [[ ! -f "$ROOT_DIR/mods/adb_keys" ]]; then
  echo "ERROR: Falta $ROOT_DIR/mods/adb_keys" >&2
  exit 1
fi

if [[ ! -f "$ROOT_DIR/mods/build.prop.append" ]]; then
  echo "ERROR: Falta $ROOT_DIR/mods/build.prop.append" >&2
  exit 1
fi

mkdir -p "$ROOT_DIR/work/extracted" "$ROOT_DIR/out"

if [[ ! -f "$ROOT_DIR/work/extracted/product.img" ]]; then
  if [[ ! -f "$ZIP_PATH" ]]; then
    echo "ERROR: Falta $ZIP_PATH" >&2
    exit 1
  fi
  echo "==> Extrayendo product.img desde payload.bin..."
  docker run --rm -v "$ROOT_DIR:/workspace" oneplus7t-patcher bash -c '
    unzip -o -j /workspace/base/lineage-24.0-20261204-nightly-hotdogb-signed.zip payload.bin -d /workspace/work
    payload_dumper --partitions product --out /workspace/work/extracted /workspace/work/payload.bin
    rm -f /workspace/work/payload.bin
  '
fi

echo "==> Copiando product.img a out/product.img y aplicando parches headless..."
cp "$ROOT_DIR/work/extracted/product.img" "$ROOT_DIR/out/product.img"

docker run --rm --privileged -v "$ROOT_DIR:/workspace" oneplus7t-patcher bash -c '
  set -euo pipefail
  IMG="/workspace/out/product.img"
  MNT="/tmp/mnt_product"
  mkdir -p "$MNT"
  mount -o rw,loop "$IMG" "$MNT"
  trap "umount \"$MNT\"" EXIT

  # 1. Inyectar adb_keys en /product/etc/security/adb_keys
  mkdir -p "$MNT/etc/security"
  cp /workspace/mods/adb_keys "$MNT/etc/security/adb_keys"
  chown 0:0 "$MNT/etc/security" "$MNT/etc/security/adb_keys"
  chmod 0755 "$MNT/etc/security"
  chmod 0644 "$MNT/etc/security/adb_keys"

  python3 -c "
import os
os.setxattr(\"$MNT/etc/security\", \"security.selinux\", b\"u:object_r:system_file:s0\0\")
os.setxattr(\"$MNT/etc/security/adb_keys\", \"security.selinux\", b\"u:object_r:adb_keys_file:s0\0\")
"

  # 1b. Reactivar adb vía configfs=1 al completar el arranque (saltando Gadget HAL sin adb)
  cat > "$MNT/etc/init/init.adb_headless.rc" << "EOF"
on property:sys.boot_completed=1
    setprop sys.usb.configfs 1
    setprop sys.usb.config none
    setprop persist.sys.usb.config adb
    setprop sys.usb.config adb
EOF
  chown 0:0 "$MNT/etc/init/init.adb_headless.rc"
  chmod 0644 "$MNT/etc/init/init.adb_headless.rc"
  python3 -c "
import os
os.setxattr(\"$MNT/etc/init/init.adb_headless.rc\", \"security.selinux\", b\"u:object_r:system_file:s0\0\")
"

  # 2. Parchear /product/etc/build.prop de forma idempotente
  python3 -c "
import os

prop_path = \"$MNT/etc/build.prop\"
append_path = \"/workspace/mods/build.prop.append\"

with open(prop_path, \"r\", encoding=\"utf-8\") as f:
    lines = f.read().splitlines()

overrides = {}
with open(append_path, \"r\", encoding=\"utf-8\") as f:
    for line in f:
        line = line.strip()
        if not line or line.startswith(\"#\"):
            continue
        k, v = line.split(\"=\", 1)
        overrides[k] = v

new_lines = []
seen = set()
for line in lines:
    if \"=\" in line and not line.lstrip().startswith(\"#\"):
        k = line.split(\"=\", 1)[0]
        if k in overrides:
            new_lines.append(f\"{k}={overrides[k]}\")
            seen.add(k)
            continue
    new_lines.append(line)

for k, v in overrides.items():
    if k not in seen:
        new_lines.append(f\"{k}={v}\")

with open(prop_path, \"w\", encoding=\"utf-8\") as f:
    f.write(\"\\n\".join(new_lines) + \"\\n\")

os.chown(prop_path, 0, 0)
os.chmod(prop_path, 0o600)
os.setxattr(prop_path, \"security.selinux\", b\"u:object_r:system_file:s0\0\")
"

  echo "--- Verificación dentro de la imagen montada ---"
  ls -laZ "$MNT/etc/security/adb_keys" "$MNT/etc/build.prop"
  tail -n 6 "$MNT/etc/build.prop"
'

echo "==> Verificando integridad ext4 de out/product.img..."
docker run --rm -v "$ROOT_DIR:/workspace" oneplus7t-patcher e2fsck -fn /workspace/out/product.img

ls -lh "$ROOT_DIR/out/product.img"
echo "==> Listo: out/product.img generado y verificado."
```

Lo que no es evidente:

- **`--privileged`** hace falta para montar la imagen como dispositivo de bucle. Los otros dos `docker run` no lo llevan.
- **Las etiquetas de SELinux se ponen a mano.** Un fichero creado desde el contenedor no recibe etiqueta de Android, y sin ella el sistema no lo deja leer. Se escriben como atributo extendido `security.selinux`: `adb_keys_file` para la clave y `system_file` para lo demás.
- **`build.prop` queda con el modo 0600**, el mismo que trae la imagen original.
- **La mezcla de propiedades es idempotente**: si la clave ya existe se sustituye, y si no, se añade al final. Se puede ejecutar dos veces sin duplicar líneas.
- **El fichero de `init`** se dispara con `sys.boot_completed=1`. El modo de USB que el sistema elige al arrancar (`sys.usb.configfs=2`) dejaba el móvil solo como MTP; al forzar `sys.usb.configfs=1` vuelve a levantar ADB.

La parte final de la salida:

```text
--- Verificación dentro de la imagen montada ---
-rw-------. 1 root root u:object_r:system_file:s0   4392 Dec  8 13:44 /tmp/mnt_product/etc/build.prop
-rw-r--r--. 1 root root u:object_r:adb_keys_file:s0  741 Dec  8 13:44 /tmp/mnt_product/etc/security/adb_keys
ro.com.android.mobiledata=false
# end of file

persist.sys.usb.config=mtp,adb
ro.setupwizard.mode=DISABLED
ro.adb.secure=0
==> Verificando integridad ext4 de out/product.img...
e2fsck 1.47.0 (5-Feb-2023)
Pass 1: Checking inodes, blocks, and sizes
Pass 2: Checking directory structure
Pass 3: Checking directory connectivity
Pass 4: Checking reference counts
Pass 5: Checking group summary information
product: 654/153216 files (0.3% non-contiguous), 133941/611928 blocks
```

Comparando la imagen original con la modificada, las únicas diferencias son esas tres: `etc/build.prop` cambia, y aparecen `etc/init/init.adb_headless.rc` y `etc/security/`.

## La partición system_ext

Mismo método, un solo cambio. El script conserva el modo original del fichero en lugar de fijarlo.

```bash
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ZIP_PATH="$ROOT_DIR/base/lineage-24.0-20261204-nightly-hotdogb-signed.zip"

mkdir -p "$ROOT_DIR/work/extracted" "$ROOT_DIR/out"

if [[ ! -f "$ROOT_DIR/work/extracted/system_ext.img" ]]; then
  echo "==> Extrayendo system_ext.img desde payload.bin..."
  docker run --rm -v "$ROOT_DIR:/workspace" oneplus7t-patcher bash -c '
    unzip -o -j /workspace/base/lineage-24.0-20261204-nightly-hotdogb-signed.zip payload.bin -d /workspace/work
    payload_dumper --partitions system_ext --out /workspace/work/extracted /workspace/work/payload.bin
    rm -f /workspace/work/payload.bin
  '
fi

echo "==> Copiando system_ext.img a out/system_ext.img y aplicando ro.adb.secure=0..."
cp "$ROOT_DIR/work/extracted/system_ext.img" "$ROOT_DIR/out/system_ext.img"

docker run --rm --privileged -v "$ROOT_DIR:/workspace" oneplus7t-patcher bash -c '
  set -euo pipefail
  IMG="/workspace/out/system_ext.img"
  MNT="/tmp/mnt_system_ext"
  mkdir -p "$MNT"
  mount -o rw,loop "$IMG" "$MNT"
  trap "umount \"$MNT\"" EXIT

  python3 -c "
import os
prop_path = \"$MNT/etc/build.prop\"
orig_mode = os.stat(prop_path).st_mode & 0o777
with open(prop_path, \"r\", encoding=\"utf-8\") as f:
    lines = f.read().splitlines()
new_lines = []
found = False
for line in lines:
    if line.startswith(\"ro.adb.secure=\"):
        new_lines.append(\"ro.adb.secure=0\")
        found = True
    else:
        new_lines.append(line)
if not found:
    new_lines.append(\"ro.adb.secure=0\")
with open(prop_path, \"w\", encoding=\"utf-8\") as f:
    f.write(\"\\n\".join(new_lines) + \"\\n\")
os.chown(prop_path, 0, 0)
os.chmod(prop_path, orig_mode)
os.setxattr(prop_path, \"security.selinux\", b\"u:object_r:system_file:s0\0\")
"
  ls -laZ "$MNT/etc/build.prop"
  grep "ro.adb.secure" "$MNT/etc/build.prop"
'

docker run --rm -v "$ROOT_DIR:/workspace" oneplus7t-patcher e2fsck -fn /workspace/out/system_ext.img
ls -lh "$ROOT_DIR/out/system_ext.img"
```

En la salida, la línea que importa es `ro.adb.secure=0`, y `e2fsck` termina con `system_ext: 3758/36800 files (0.2% non-contiguous), 123995/147150 blocks`. `build.prop` es el único fichero que difiere de la imagen original.

## Regenerarlo todo de una vez

`build_all.sh` construye la imagen Docker si falta y lanza los tres scripts, incluido el del recovery.

```bash
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# 1. Construir imagen Docker si no existe
if ! docker image inspect oneplus7t-patcher >/dev/null 2>&1; then
  echo "==> Construyendo imagen Docker oneplus7t-patcher..."
  docker build -t oneplus7t-patcher -f "$ROOT_DIR/scripts/Dockerfile" "$ROOT_DIR/scripts"
fi

# 2. Regenerar las tres imágenes parcheadas headless en out/
"$ROOT_DIR/scripts/patch_product.sh"
"$ROOT_DIR/scripts/patch_system_ext.sh"
"$ROOT_DIR/scripts/patch_recovery.sh"

echo "==> Todas las imágenes parcheadas listas en $ROOT_DIR/out/:"
ls -lh "$ROOT_DIR/out/"
```

Con la imagen Docker ya construida, las tres imágenes salieron en 56 segundos:

| Imagen | Tamaño |
|---|---|
| `out/product.img` | 2,4 GB |
| `out/system_ext.img` | 584 MB |
| `out/recovery.img` | 96 MB |

Hace falta espacio: además del zip (1,2 GB), unos 7,5 GB entre el `payload.bin` temporal, las particiones extraídas en `work/` y las modificadas en `out/`. Las dos carpetas se pueden vaciar después de grabar, porque todo se regenera.

## Grabar las imágenes

En este móvil `product` y `system_ext` no son particiones físicas. Son particiones lógicas dentro de `super`, junto con `system`, `vendor`, `vendor_dlkm` y `odm`, cada una en sus variantes `_a` y `_b`. El `fastboot` del bootloader no sabe escribir en ellas; hay que entrar en **fastbootd**, el fastboot en espacio de usuario que vive en el recovery.

```bash
# Desde Android o desde el recovery
adb reboot fastboot
# O, si el móvil ya está en el bootloader
fastboot reboot fastboot

# Debe responder "yes"
fastboot getvar is-userspace

fastboot flash product out/product.img
fastboot flash system_ext out/system_ext.img
fastboot reboot
```

`fastboot` escribe en el slot activo, que en este móvil es `_a`.

!!! warning "El orden con los complementos importa"
    Las imágenes modificadas salen del zip limpio de LineageOS. Si después de instalar el sistema añadiste algo que escribe en `product` o en `system_ext` (un paquete de aplicaciones de Google, por ejemplo), grabar encima estas imágenes lo borra. Lo prudente es grabar primero las imágenes modificadas e instalar los complementos después. Las notas del proyecto no recogen en qué orden se hizo en este móvil.

!!! warning "Una actualización lo deshace"
    Cualquier actualización de LineageOS vuelve a escribir `product` y `system_ext` originales, y el móvil arrancaría otra vez con ADB cerrado. Por eso el actualizador queda desactivado, como se ve en [los ajustes para 24/7](oneplus7t_ajustes_24x7.md). Para actualizar hay que repetir todo con el zip nuevo.

## Comprobar el resultado

Con el móvil arrancado y el cable puesto, sin haber aceptado nada en la pantalla:

```bash
adb devices
adb shell getprop ro.adb.secure
adb shell getprop ro.boot.verifiedbootstate
adb shell getprop sys.usb.config
```

El móvil debe aparecer como `device`, no como `unauthorized`. Las dos primeras propiedades deben devolver `0` y `orange`.

Si es el primer arranque con `/data` limpio, falta un paso: al haber desactivado el asistente, Android no se da por configurado y no muestra ni lanzador ni botones. Se arregla por ADB y está en [los ajustes para 24/7](oneplus7t_ajustes_24x7.md#terminar-el-primer-arranque).

## Troubleshooting

| Síntoma | Causa | Arreglo |
|---|---|---|
| Bucle de arranque después de grabar | Se puso `ro.debuggable=1` en `system` | Regrabar la partición original. Ese valor solo va en el recovery |
| El móvil aparece como `unauthorized` | `ro.adb.secure` sigue valiendo 1: falta `system_ext`, o el bootloader está bloqueado | Grabar también `system_ext` y comprobar `ro.boot.verifiedbootstate` |
| El ordenador ve el móvil solo como almacenamiento (MTP) | El modo de USB elegido al arrancar no incluye ADB | Comprobar que `init.adb_headless.rc` está en `product` y que el arranque ha terminado |
| `fastboot` no encuentra la partición `product` | El móvil está en el bootloader, no en fastbootd | `fastboot reboot fastboot` y comprobar `is-userspace` |
| El contenedor no consigue montar la imagen | Falta `--privileged`, o la imagen no es un ext4 que se pueda montar en escritura | Revisar el `docker run`; si la ROM usa EROFS este método no vale |
| `e2fsck` informa de errores | La imagen quedó a medias (falta de espacio, contenedor interrumpido) | No grabarla. Borrar `out/` y volver a generar |
| Arranca, pero sin lanzador ni botones de navegación | El asistente está desactivado y Android no se da por configurado | Marcar el móvil como configurado por ADB |

## Buenas prácticas

- **Graba antes el recovery modificado.** Si el sistema no arranca, es la forma de entrar sin pantalla. Está en [Recovery con ADB root](oneplus7t_recovery_adb_root.md).
- **Trabaja siempre sobre una copia.** Los scripts ya lo hacen: lo extraído se queda en `work/` y lo modificado sale en `out/`.
- **No grabes nada que `e2fsck` no dé por bueno.**
- **Un zip, unas imágenes.** El nombre del zip está escrito en los scripts. Con otra compilación hay que cambiarlo, volver a generar y volver a mirar qué trae cada `build.prop`, porque lo de esta página es de una compilación concreta.
- **Guarda `adb_keys` fuera de cualquier repositorio.** Es una clave pública, pero identifica a tu ordenador.

## Referencias

- [Recorrido completo: un OnePlus 7T con la pantalla rota como servidor doméstico](oneplus7t_servidor_domestico.md)
- [Instalación de LineageOS en `hotdogb`](https://wiki.lineageos.org/devices/hotdogb/install/)
- [`adbd`: cuándo se exige autorización (`daemon/main.cpp`)](https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/daemon/main.cpp)
- [`init`: orden de carga de los `build.prop` (`property_service.cpp`)](https://android.googlesource.com/platform/system/core/+/refs/heads/main/init/property_service.cpp)
- [AOSP: fastboot en espacio de usuario (fastbootd)](https://source.android.com/docs/core/architecture/bootloader/fastbootd)
- [AOSP: particiones dinámicas](https://source.android.com/docs/core/ota/dynamic_partitions/implement)
- [AOSP: Android Verified Boot](https://source.android.com/docs/security/features/verifiedboot/avb)
- [payload-dumper en PyPI](https://pypi.org/project/payload-dumper/)
