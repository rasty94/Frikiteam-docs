---
title: "Recovery de LineageOS con ADB root: reempaquetar el ramdisk"
description: "Cómo modificar el recovery de LineageOS 24.0 de un OnePlus 7T para entrar por ADB sin tocar el móvil: la cabecera de la imagen de arranque v2, el ramdisk en LZ4 y cpio, el script completo y el formateo de /data en ext4."
keywords: "lineageos recovery, adb root, recovery.img, boot image header v2, ramdisk, lz4, cpio, prop.default, ro.debuggable, hotdogb, oneplus 7t, mke2fs, userdata ext4, sideload"
tags: ['linux', 'docker', 'troubleshooting']
updated: 2026-12-08
difficulty: advanced
estimated_time: 23 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "Bootloader desbloqueado"
  - "Docker, `adb` y `fastboot` en el ordenador"
  - "El contenedor de la página de ADB sin pantalla"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Recovery de LineageOS con ADB root: reempaquetar el ramdisk

## El problema

Dejar ADB abierto en el sistema, como explica [ADB sin pantalla](oneplus7t_adb_sin_pantalla.md), cubre el día a día. No cubre el día en que el sistema no arranca, o en que hay que formatear `/data` o instalar un zip. Para eso está el recovery, y el recovery de LineageOS se maneja con los botones de volumen mirando un menú en la pantalla.

Con la pantalla rota hace falta que el recovery también arranque con ADB abierto, y con root, que es lo que permite formatear particiones desde una shell. El recovery no está en una partición con sistema de ficheros: es una imagen de arranque con un kernel y un ramdisk. Hay que desmontarla, cambiar dos propiedades dentro del ramdisk y volver a montarla sin que cambie de tamaño.

!!! info "Qué está probado y qué no"
    El script se ejecutó de nuevo el 08/12/2026 sobre el `recovery.img` de la compilación `24.0-20261204-NIGHTLY` de `hotdogb`. Las cifras de la página son de esa ejecución, y la imagen resultante se volvió a desmontar para comprobar cada campo.

    El grabado y el uso del recovery se han hecho en un único OnePlus 7T europeo (HD1903). Las notas del proyecto no guardan el comando literal con el que se grabó; el que aparece es el de la guía de instalación de LineageOS.

!!! warning "Root sin contraseña por el cable"
    Con este recovery, quien conecte un cable y reinicie el móvil en modo recovery tiene una shell de root. Es la red de seguridad de un móvil que vive en casa, no una configuración para un móvil de uso diario.

## 📋 Tabla de Contenidos

- [Qué trae el recovery original](#que-trae-el-recovery-original)
- [Anatomía de recovery.img](#anatomia-de-recoveryimg)
- [El script](#el-script)
- [Comprobar la imagen antes de grabarla](#comprobar-la-imagen-antes-de-grabarla)
- [Grabarla](#grabarla)
- [Para qué sirve después](#para-que-sirve-despues)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Qué trae el recovery original

Dentro del ramdisk hay un fichero `prop.default` con las propiedades de arranque. En esta compilación trae:

| Propiedad | Valor original | Valor modificado |
|---|---|---|
| `ro.secure` | `1` | `1` (no se toca) |
| `ro.debuggable` | `0` | `1` |
| `ro.adb.secure` | `1` | `0` |

Además, en la raíz del ramdisk hay un enlace simbólico `adb_keys` que apunta a `/product/etc/security/adb_keys`, un fichero que no existe. El script lo crea con la clave pública del ordenador.

El `init.rc` del recovery define el servicio `adbd` como desactivado y lo arranca cuando el modo de USB pasa a `adb`. También reinicia `adbd` cuando `service.adb.root` vale 1, que es lo que hace `adb root`, y eso solo se permite en una compilación depurable. De ahí que el cambio que importa sea `ro.debuggable=1`.

!!! note "Esto es distinto del sistema"
    En `system`, `ro.debuggable=1` rompe el arranque de esta compilación. En el recovery no: es otra imagen, con su propio ramdisk y sus propias propiedades.

## Anatomía de recovery.img

La imagen usa la cabecera de arranque de Android en su versión 2. Estos son los campos que lee el script y lo que valen en esta imagen:

| Desplazamiento | Campo | Valor |
|---|---|---|
| 0 | `magic` | `ANDROID!` |
| 8 | `kernel_size` | 49 111 064 |
| 16 | `ramdisk_size` | 18 968 602 |
| 24 | `second_size` | 0 |
| 36 | `page_size` | 4096 |
| 40 | `header_version` | 2 |
| 1632 | `recovery_dtbo_size` | 3 215 360 |
| 1636 | `recovery_dtbo_offset` | 68 091 904 |
| 1644 | `header_size` | 1660 |
| 1648 | `dtb_size` | 9 053 968 |

Detrás de la cabecera van las piezas, cada una alineada a páginas de 4096 bytes:

```text
┌──────────┬────────┬─────────┬───────────────┬─────┬─────────┐
│ cabecera │ kernel │ ramdisk │ recovery_dtbo │ dtb │ relleno │
│ 1 página │        │         │               │     │ (ceros) │
└──────────┴────────┴─────────┴───────────────┴─────┴─────────┘
```

El fichero entero mide 100 663 296 bytes (96 MiB), que es el tamaño de la partición. El ramdisk es un archivo `cpio` en formato `newc` comprimido con LZ4 en su formato antiguo; empieza por los bytes `02 21 4c 18`.

Como el ramdisk cambia de tamaño, todo lo que va detrás se desplaza. Por eso hay que corregir dos campos de la cabecera: `ramdisk_size` y `recovery_dtbo_offset`.

## El script

Usa el mismo contenedor que [ADB sin pantalla](oneplus7t_adb_sin_pantalla.md#el-entorno-un-contenedor-con-cuatro-herramientas), esta vez sin privilegios, porque no se monta nada. Parte de `base/recovery.img`, el recovery que se descarga junto al zip de LineageOS.

```bash
#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

if [[ ! -f "$ROOT_DIR/base/recovery.img" ]]; then
  echo "ERROR: Falta $ROOT_DIR/base/recovery.img" >&2
  exit 1
fi

if [[ ! -f "$ROOT_DIR/mods/adb_keys" ]]; then
  echo "ERROR: Falta $ROOT_DIR/mods/adb_keys" >&2
  exit 1
fi

mkdir -p "$ROOT_DIR/out"

docker run --rm -v "$ROOT_DIR:/workspace" oneplus7t-patcher bash -c '
  set -euo pipefail
  WORK="/tmp/rec_patch"
  rm -rf "$WORK" && mkdir -p "$WORK/rd"

  python3 -c "
import struct
with open(\"/workspace/base/recovery.img\", \"rb\") as f:
    data = f.read()
vals = struct.unpack(\"<8s10I\", data[:48])
ksize, rsize, psize = vals[1], vals[3], vals[8]
kpages = (ksize + psize - 1) // psize
rpages = (rsize + psize - 1) // psize
roff = psize + kpages * psize
tail_off = psize + (kpages + rpages) * psize
rec_dtbo_size, _, _, dtb_size, _ = struct.unpack(\"<IQIIQ\", data[1632:1660])
dtbo_pages = (rec_dtbo_size + psize - 1) // psize
dtb_pages = (dtb_size + psize - 1) // psize
tail_useful = (dtbo_pages + dtb_pages) * psize

with open(\"$WORK/hdr.bin\", \"wb\") as f: f.write(data[:psize])
with open(\"$WORK/kernel.bin\", \"wb\") as f: f.write(data[psize:psize+ksize])
with open(\"$WORK/ramdisk.lz4\", \"wb\") as f: f.write(data[roff:roff+rsize])
with open(\"$WORK/tail.bin\", \"wb\") as f: f.write(data[tail_off:tail_off+tail_useful])
print(f\"Extracted: ksize={ksize}, rsize={rsize}, psize={psize}, tail_useful={tail_useful}\")
"

  cd "$WORK/rd"
  lz4 -dc "$WORK/ramdisk.lz4" | cpio -idmu 2>/dev/null

  # 1. Parchear prop.default (ro.adb.secure=0, ro.debuggable=1)
  python3 -c "
with open(\"prop.default\", \"r\", encoding=\"utf-8\") as f:
    lines = f.read().splitlines()

overrides = {
    \"ro.adb.secure\": \"0\",
    \"ro.debuggable\": \"1\",
}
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

with open(\"prop.default\", \"w\", encoding=\"utf-8\") as f:
    f.write(\"\\n\".join(new_lines) + \"\\n\")
"

  # 2. Inyectar también adb_keys en product/etc/security/adb_keys del ramdisk
  mkdir -p product/etc/security
  cp /workspace/mods/adb_keys product/etc/security/adb_keys
  chmod 0644 product/etc/security/adb_keys

  # 3. Reempaquetar ramdisk con cpio (newc) + lz4 -l (legacy format para Android)
  find . | LC_ALL=C sort | cpio -o -H newc --quiet | lz4 -l -9 -c > "$WORK/ramdisk_new.lz4"
  file "$WORK/ramdisk_new.lz4"

  # 4. Reconstruir out/recovery.img v2
  python3 -c "
import struct, os
with open(\"$WORK/hdr.bin\", \"rb\") as f: hdr = bytearray(f.read())
with open(\"$WORK/kernel.bin\", \"rb\") as f: kernel = f.read()
with open(\"$WORK/ramdisk_new.lz4\", \"rb\") as f: rdisk = f.read()
with open(\"$WORK/tail.bin\", \"rb\") as f: tail = f.read()

orig_total = os.path.getsize(\"/workspace/base/recovery.img\")
vals = struct.unpack(\"<8s10I\", hdr[:48])
ksize, psize = vals[1], vals[8]
rsize_new = len(rdisk)
kpages = (ksize + psize - 1) // psize
rpages_new = (rsize_new + psize - 1) // psize
tail_off_new = psize + (kpages + rpages_new) * psize

# Actualizar ramdisk_size (offset 16) y recovery_dtbo_offset (offset 1636)
struct.pack_into(\"<I\", hdr, 16, rsize_new)
struct.pack_into(\"<Q\", hdr, 1636, tail_off_new)

def pad(b):
    rem = len(b) % psize
    return b + (b\"\\x00\" * (psize - rem) if rem else b\"\")

out_bytes = bytes(hdr) + pad(kernel) + pad(rdisk) + tail
if len(out_bytes) > orig_total:
    raise RuntimeError(f\"Imagen demasiado grande: {len(out_bytes)} > {orig_total}\")
out_bytes = out_bytes + b\"\\x00\" * (orig_total - len(out_bytes))

with open(\"/workspace/out/recovery.img\", \"wb\") as f:
    f.write(out_bytes)
print(f\"Built out/recovery.img: rsize_new={rsize_new}, tail_off_new={tail_off_new}, total={len(out_bytes)}\")
"
'
ls -lh "$ROOT_DIR/out/recovery.img"
```

Los cuatro pasos:

1. **Trocear.** Lee la cabecera y separa la página de cabecera, el kernel, el ramdisk y la cola (`recovery_dtbo` más `dtb`).
2. **Modificar el ramdisk.** Lo descomprime, cambia las dos propiedades en `prop.default` y añade la clave en `product/etc/security/adb_keys`.
3. **Volver a empaquetar.** `cpio` en formato `newc` y `lz4 -l`, que genera el formato antiguo que espera el kernel. Los ficheros se ordenan para que el resultado sea reproducible.
4. **Recomponer.** Escribe el tamaño nuevo del ramdisk en el desplazamiento 16 y el nuevo desplazamiento de `recovery_dtbo` en el 1636, concatena las piezas y rellena con ceros hasta el tamaño original. Si el resultado no cabe, se detiene con un error en lugar de generar una imagen mayor que la partición.

La salida:

```text
Extracted: ksize=49111064, rsize=18968602, psize=4096, tail_useful=12271616
/tmp/rec_patch/ramdisk_new.lz4: LZ4 compressed data (v0.1-v0.9)
Built out/recovery.img: rsize_new=19014807, tail_off_new=68136960, total=100663296
```

El ramdisk crece 46 205 bytes y la cola se desplaza de 68 091 904 a 68 136 960.

!!! note "Lo que el script da por hecho"
    Que la cabecera es de la versión 2, que no hay segunda etapa (`second_size` vale 0) y que el ramdisk está en LZ4 antiguo. Tampoco recalcula el campo `id` de la cabecera, que es un resumen del contenido. En este móvil, con el bootloader desbloqueado, la imagen arranca así. En otro modelo conviene comprobar esos tres supuestos antes de usarlo.

## Comprobar la imagen antes de grabarla

Volviendo a leer la imagen generada y comparándola con la original:

- El kernel es idéntico byte a byte.
- La cola (`recovery_dtbo` y `dtb`) es idéntica, solo que desplazada.
- En la cabecera cambian cuatro bytes: los tres del nuevo `ramdisk_size` (desplazamientos 16 a 18) y uno del nuevo `recovery_dtbo_offset` (1637).
- El ramdisk pasa de 595 a 598 entradas: los directorios `product/etc` y `product/etc/security`, y el fichero `adb_keys`.
- En `prop.default` cambian las líneas 73 (`ro.debuggable`) y 639 (`ro.adb.secure`).

Una comprobación rápida que se puede repetir es mirar la cabecera con Python:

```bash
python3 - out/recovery.img <<'EOF'
import struct, sys
d = open(sys.argv[1], "rb").read()
v = struct.unpack("<8s10I", d[:48])
dtbo_size, dtbo_off, hdr_size, dtb_size, _ = struct.unpack("<IQIIQ", d[1632:1660])
print("magic", v[0], "version", v[9], "page", v[8])
print("kernel", v[1], "ramdisk", v[3], "second", v[5])
print("recovery_dtbo_offset", dtbo_off, "total", len(d))
EOF
```

En la imagen modificada devuelve `ramdisk 19014807`, `recovery_dtbo_offset 68136960` y `total 100663296`.

## Grabarla

El recovery sí es una partición física, así que se graba desde el bootloader:

```bash
adb reboot bootloader
fastboot flash recovery out/recovery.img
```

Guarda `base/recovery.img` sin tocar. Si la imagen modificada no arrancase, el bootloader sigue respondiendo a `fastboot` y basta con grabar la original.

## Para qué sirve después

Para entrar:

```bash
adb reboot recovery
adb devices        # el móvil aparece en estado "recovery"
adb shell
```

Según las notas del proyecto, la shell entra ya como root. Si no fuera así, `adb root` lo consigue, porque el recovery modificado es depurable.

### Formatear /data en ext4

Es el caso que justifica todo esto. En este modelo, LineageOS 24.0 monta `userdata` como ext4. Lo dice el `recovery.fstab` de la propia imagen:

```text
/dev/block/by-name/metadata              /metadata  ext4  noatime,nosuid,nodev,discard  ...
/dev/block/bootdevice/by-name/userdata   /data      ext4  noatime,nosuid,nodev,barrier=1,noauto_da_alloc,discard,inlinecrypt  ...
```

`fastboot -w` formatea en f2fs, y con ese formato el sistema no monta `/data`. Desde la shell del recovery:

!!! danger "Borra todo lo que hay en el móvil"
    Estos dos comandos destruyen `/data` entero, sin preguntar. Y después no crees nada dentro antes del primer arranque: crear `/data/misc` a mano choca con el cifrado por ficheros y el arranque falla con `set_policy_failed:/data/misc`.

```bash
mke2fs -t ext4 -F -b 4096 /dev/block/by-name/metadata
mke2fs -t ext4 -F -b 4096 -O encrypt,quota,verity /dev/block/bootdevice/by-name/userdata
```


### Instalar un zip

```bash
adb reboot sideload
adb sideload paquete.zip
```

Si el paquete no lleva la firma de LineageOS, el recovery pide confirmación en la pantalla. Eso no se salva por ADB: en este móvil se acepta a ciegas con una pulsación de bajar volumen y otra de encendido.

### Entrar en fastbootd

Las particiones lógicas (`product`, `system_ext`) se graban desde fastbootd, que forma parte del recovery. Con `adb reboot fastboot` se llega sin tocar un botón.

## Troubleshooting

| Síntoma | Causa | Arreglo |
|---|---|---|
| El script termina con «Imagen demasiado grande» | El ramdisk nuevo no cabe en el hueco que deja la partición | Revisar qué se ha añadido al ramdisk. Con la clave y las dos propiedades sobran unos 19 MB |
| El recovery no arranca tras grabarlo | Alguno de los supuestos del script no se cumple en esa imagen | Grabar `base/recovery.img` desde el bootloader y comprobar la versión de la cabecera |
| `adb devices` muestra `unauthorized` en el recovery | Se grabó la imagen original, no la modificada | Comprobar `ro.adb.secure` en el `prop.default` de la imagen y volver a grabar |
| El sistema no monta `/data` después de formatear | Se formateó con `fastboot -w`, en f2fs | Formatear `metadata` y `userdata` en ext4 desde el recovery |
| El arranque falla con `set_policy_failed:/data/misc` | Se creó algo en `/data` antes del primer arranque | Volver a formatear y arrancar sin tocar `/data` |
| `lz4` no reconoce el ramdisk | El ramdisk de esa imagen usa otra compresión | Mirar los primeros bytes del ramdisk; este script solo sirve para LZ4 antiguo |

## Buenas prácticas

- **Graba el recovery modificado antes que nada.** Es lo que te deja corregir el resto sin pantalla.
- **Conserva el original** junto al modificado.
- **Comprueba la cabecera** de la imagen generada antes de grabarla.
- **Vuelve a generarlo con cada compilación.** El recovery se descarga con el zip y debe corresponder a la misma versión.
- **No lo dejes en un móvil que salga de casa.**

## Referencias

- [Recorrido completo: un OnePlus 7T con la pantalla rota como servidor doméstico](oneplus7t_servidor_domestico.md)
- [ADB sin pantalla: parchear product y system_ext](oneplus7t_adb_sin_pantalla.md)
- [AOSP: cabecera de la imagen de arranque](https://source.android.com/docs/core/architecture/bootloader/boot-image-header)
- [`adbd`: privilegios y autorización (`daemon/main.cpp`)](https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/daemon/main.cpp)
- [AOSP: fastboot en espacio de usuario (fastbootd)](https://source.android.com/docs/core/architecture/bootloader/fastbootd)
- [Instalación de LineageOS en `hotdogb`](https://wiki.lineageos.org/devices/hotdogb/install/)
