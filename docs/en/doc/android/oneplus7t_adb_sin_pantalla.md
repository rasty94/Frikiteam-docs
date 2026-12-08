---
title: "ADB without a screen on LineageOS: patching product and system_ext"
description: "How to leave ADB open from the first boot on a OnePlus 7T running LineageOS 24.0 without touching the screen: extract product and system_ext from the zip, modify them in a Docker container and flash them from fastbootd. With the full scripts."
keywords: "adb without screen, ro.adb.secure, adb_keys, lineageos 24.0, hotdogb, oneplus 7t, product.img, system_ext.img, payload.bin, payload-dumper, fastbootd, dynamic partitions, selinux"
tags: ['linux', 'docker', 'troubleshooting']
updated: 2026-12-08
difficulty: advanced
estimated_time: 36 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "Unlocked bootloader and LineageOS already installed"
  - "Docker, `adb` and `fastboot` on the computer"
  - "Having read the full OnePlus 7T walkthrough"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# ADB without a screen on LineageOS: patching product and system_ext

## The problem

A freshly installed Android, or one whose `/data` has just been wiped, boots with USB debugging off. Turning it on means going through the setup wizard, opening the settings and, when the cable is plugged in, accepting a dialog on the phone itself. All of that is done by looking at the screen and touching it.

On a phone with a broken screen you cannot. And on this OnePlus 7T, with LineageOS 24.0, there is no video output over USB-C to save the day either, as I explain in [the full walkthrough](oneplus7t_servidor_domestico.md).

The solution is for the system to boot with ADB already open. That is not a setting: it lives in read-only partitions, so you have to pull them out of the LineageOS zip, change them and flash the changed ones. This page explains what gets changed, why it works and which scripts do it.

!!! info "What has been tested and what has not"
    The scripts on this page were run again on 8 December 2026 against `lineage-24.0-20261204-nightly-hotdogb-signed.zip`. The outputs and figures shown come from that run, and the contents of the images were checked by mounting them.

    Flashing and booting have been done once, on a single European OnePlus 7T (HD1903, `hotdogb`). The `fastboot` commands in [Flashing the images](#flashing-the-images) are the ones AOSP documents: the project notes do not keep the literal ones that were used, and they have not been repeated to write this page.

!!! warning "This opens the phone to anyone with a cable"
    With `ro.adb.secure=0`, whoever plugs in a USB cable gets a shell without anyone accepting anything. It makes sense on a phone with no data that lives plugged in at home. Do not do it on one that leaves the house.

## 📋 Table of Contents

- [What decides whether ADB asks for permission](#what-decides-whether-adb-asks-for-permission)
- [What gets changed](#what-gets-changed)
- [The environment: a container with four tools](#the-environment-a-container-with-four-tools)
- [The input files](#the-input-files)
- [The product partition](#the-product-partition)
- [The system_ext partition](#the-system_ext-partition)
- [Rebuilding everything in one go](#rebuilding-everything-in-one-go)
- [Flashing the images](#flashing-the-images)
- [Checking the result](#checking-the-result)
- [Troubleshooting](#troubleshooting)
- [Best practices](#best-practices)
- [References](#references)

## What decides whether ADB asks for permission

`adbd`, the phone's ADB service, requires authorisation unless the `ro.adb.secure` property is 0. But it does not always obey it: according to the AOSP code, it only reads it if the build is debuggable (`ro.debuggable=1`) or if the bootloader is unlocked (`ro.boot.verifiedbootstate=orange`). In any other case it asks for authorisation, whatever the property says.

This is what the build ships, as seen inside the extracted images:

| Where | What is there |
|---|---|
| `/system/build.prop` | `ro.build.type=userdebug`, `ro.secure=1` and `ro.debuggable=0`. It does not define `ro.adb.secure` |
| `/system_ext/etc/build.prop` | `ro.adb.secure=1`, on line 60 |
| `/product/etc/build.prop` | It does not define `ro.adb.secure`, the USB mode or anything about the wizard |
| `/adb_keys`, in the root of `system` | A symbolic link to `/product/etc/security/adb_keys`, which does not exist: `product` has no `etc/security` directory |

Three conclusions follow:

- The build is not debuggable, so what allows `ro.adb.secure=0` is the **unlocked bootloader**. With a locked bootloader this patch would be useless.
- The value that has to change is in **system_ext**.
- The factory-authorised keys are read from `/adb_keys`, which points to **product**. That is where the computer's public key can be left.

One question remains: why a system with modified partitions boots at all. Each image carries an Android Verified Boot hash tree at its end (the `product` image takes 2 546 724 864 bytes and its filesystem only 2 506 457 088; the rest is that tree and its footer, which starts with `AVBf`). Change one file and the tree no longer matches. It does not matter because, when LineageOS was installed, `vbmeta` was flashed with `--disable-verity --disable-verification`, and that check is off.

!!! danger "Do not set ro.debuggable=1 in system"
    It looks like the obvious shortcut. On this Android 17 build it causes a boot loop. `ro.debuggable=1` only goes in the recovery, which is a different image and is explained in [Recovery with ADB root](oneplus7t_recovery_adb_root.md).

## What gets changed

| Partition | Change | What for |
|---|---|---|
| **product** | In `etc/build.prop`, `persist.sys.usb.config=mtp,adb`, `ro.setupwizard.mode=DISABLED` and `ro.adb.secure=0` are added | USB with ADB from boot and no setup wizard |
| **product** | New file `etc/security/adb_keys`, with the computer's public key | So that `/adb_keys` points to something. With `ro.adb.secure=0` it never gets consulted |
| **product** | New file `etc/init/init.adb_headless.rc`: once boot completes it forces `sys.usb.configfs=1` and the `adb` mode | With a clean `/data` the USB came up as MTP only, without ADB |
| **system_ext** | In `etc/build.prop`, `ro.adb.secure=1` becomes `ro.adb.secure=0` | It is where the build defines it |

About the last one: according to the `init` code, `product` is loaded after `system_ext` and its value should win. The project notes say that changing it only in `product` was not enough, and why has not been verified. With both partitions changed the doubt stops mattering.

## The environment: a container with four tools

Everything happens inside a container, so the computer only needs Docker, `adb` and `fastboot`. The four tools doing the work are `payload-dumper` (pulls partitions out of `payload.bin`), `e2fsprogs` (checks the ext4), `lz4` and `cpio` (for the recovery).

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

The image takes 274 MB. In the run for this page it carried `payload_dumper` 0.3.0, `e2fsprogs` 1.47.0, `lz4` 1.9.4, `cpio` 2.15 and Python 3.12.3, on Docker 29.10.1 on an ARM Mac. The scripts are shown as they are, with their comments and messages in Spanish.

The scripts expect this layout:

```text
oneplus7t/
├── base/      # the LineageOS zip and recovery.img
├── mods/      # adb_keys and build.prop.append
├── scripts/   # the Dockerfile and the scripts
├── work/      # extracted partitions (temporary)
└── out/       # modified images, ready to flash
```

!!! note "It only works if the images are plain ext4"
    On this build `product` and `system_ext` are ext4 without shared blocks, which is why they can be mounted read-write. If your ROM ships them as EROFS or deduplicated ext4, mounting and editing does not work and the whole image has to be rebuilt.

## The input files

There are two, in `mods/`:

- `adb_keys`: a copy of `~/.android/adbkey.pub`, the public key `adb` generates on the computer the first time it is used.
- `build.prop.append`: the properties added to `product`.

```properties
# Parches headless para /product/etc/build.prop
persist.sys.usb.config=mtp,adb
ro.setupwizard.mode=DISABLED
ro.adb.secure=0
```

## The product partition

The script does five things: it extracts `product.img` from the zip, works on a copy, mounts it read-write inside a privileged container, applies the three changes and checks the filesystem.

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

What is not obvious:

- **`--privileged`** is needed to mount the image as a loop device. The other two `docker run` calls do not carry it.
- **SELinux labels are set by hand.** A file created from the container gets no Android label, and without one the system will not let it be read. They are written as the `security.selinux` extended attribute: `adb_keys_file` for the key and `system_file` for the rest.
- **`build.prop` ends up with mode 0600**, the same one the original image has.
- **The property merge is idempotent**: if the key already exists it is replaced, and if not, it is appended. It can be run twice without duplicating lines.
- **The `init` file** fires on `sys.boot_completed=1`. The USB mode the system picks at boot (`sys.usb.configfs=2`) left the phone as MTP only; forcing `sys.usb.configfs=1` brings ADB back up.

The last part of the output:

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

Comparing the original image with the modified one, the only differences are those three: `etc/build.prop` changes, and `etc/init/init.adb_headless.rc` and `etc/security/` appear.

## The system_ext partition

Same method, a single change. The script keeps the file's original mode instead of setting one.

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

In the output, the line that matters is `ro.adb.secure=0`, and `e2fsck` ends with `system_ext: 3758/36800 files (0.2% non-contiguous), 123995/147150 blocks`. `build.prop` is the only file that differs from the original image.

## Rebuilding everything in one go

`build_all.sh` builds the Docker image if it is missing and runs the three scripts, including the recovery one.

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

With the Docker image already built, the three images came out in 56 seconds:

| Image | Size |
|---|---|
| `out/product.img` | 2.4 GB |
| `out/system_ext.img` | 584 MB |
| `out/recovery.img` | 96 MB |

It needs room: besides the zip (1.2 GB), about 7.5 GB between the temporary `payload.bin`, the extracted partitions in `work/` and the modified ones in `out/`. Both folders can be emptied after flashing, because everything can be regenerated.

## Flashing the images

On this phone `product` and `system_ext` are not physical partitions. They are logical partitions inside `super`, together with `system`, `vendor`, `vendor_dlkm` and `odm`, each in its `_a` and `_b` variants. The bootloader's `fastboot` cannot write to them; you have to enter **fastbootd**, the userspace fastboot that lives in the recovery.

```bash
# From Android or from the recovery
adb reboot fastboot
# Or, if the phone is already in the bootloader
fastboot reboot fastboot

# Must answer "yes"
fastboot getvar is-userspace

fastboot flash product out/product.img
fastboot flash system_ext out/system_ext.img
fastboot reboot
```

`fastboot` writes to the active slot, which on this phone is `_a`.

!!! warning "The order with add-ons matters"
    The modified images come from the clean LineageOS zip. If after installing the system you added something that writes to `product` or `system_ext` (a Google apps package, for example), flashing these images on top wipes it. The safe way is to flash the modified images first and install the add-ons afterwards. The project notes do not record in which order it was done on this phone.

!!! warning "An update undoes it"
    Any LineageOS update writes the original `product` and `system_ext` again, and the phone would boot with ADB closed once more. That is why the updater is left disabled, as shown in [the 24/7 settings](oneplus7t_ajustes_24x7.md). To update, everything has to be repeated with the new zip.

## Checking the result

With the phone booted and the cable plugged in, without having accepted anything on the screen:

```bash
adb devices
adb shell getprop ro.adb.secure
adb shell getprop ro.boot.verifiedbootstate
adb shell getprop sys.usb.config
```

The phone must show up as `device`, not as `unauthorized`. The first two properties must return `0` and `orange`.

If it is the first boot with a clean `/data`, one step is missing: with the wizard disabled, Android does not consider itself set up and shows neither launcher nor buttons. It is fixed over ADB and it is in [the 24/7 settings](oneplus7t_ajustes_24x7.md#finishing-the-first-boot).

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| Boot loop after flashing | `ro.debuggable=1` was set in `system` | Flash the original partition again. That value only goes in the recovery |
| The phone shows up as `unauthorized` | `ro.adb.secure` is still 1: `system_ext` is missing, or the bootloader is locked | Flash `system_ext` too and check `ro.boot.verifiedbootstate` |
| The computer sees the phone only as storage (MTP) | The USB mode picked at boot does not include ADB | Check that `init.adb_headless.rc` is in `product` and that boot has completed |
| `fastboot` cannot find the `product` partition | The phone is in the bootloader, not in fastbootd | `fastboot reboot fastboot` and check `is-userspace` |
| The container fails to mount the image | `--privileged` is missing, or the image is not an ext4 that can be mounted read-write | Review the `docker run`; if the ROM uses EROFS this method does not apply |
| `e2fsck` reports errors | The image was left half-written (out of space, container interrupted) | Do not flash it. Delete `out/` and regenerate |
| It boots, but with no launcher or navigation buttons | The wizard is disabled and Android does not consider itself set up | Mark the phone as set up over ADB |

## Best practices

- **Flash the modified recovery first.** If the system does not boot, it is the way in without a screen. It is in [Recovery with ADB root](oneplus7t_recovery_adb_root.md).
- **Always work on a copy.** The scripts already do: what is extracted stays in `work/` and what is modified goes to `out/`.
- **Do not flash anything `e2fsck` does not approve.**
- **One zip, one set of images.** The zip name is written into the scripts. With another build you have to change it, regenerate and look again at what each `build.prop` ships, because what is on this page belongs to one specific build.
- **Keep `adb_keys` out of any repository.** It is a public key, but it identifies your computer.

## References

- [Full walkthrough: a OnePlus 7T with a broken screen as a home server](oneplus7t_servidor_domestico.md)
- [Installing LineageOS on `hotdogb`](https://wiki.lineageos.org/devices/hotdogb/install/)
- [`adbd`: when authorisation is required (`daemon/main.cpp`)](https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/daemon/main.cpp)
- [`init`: load order of the `build.prop` files (`property_service.cpp`)](https://android.googlesource.com/platform/system/core/+/refs/heads/main/init/property_service.cpp)
- [AOSP: fastboot in userspace (fastbootd)](https://source.android.com/docs/core/architecture/bootloader/fastbootd)
- [AOSP: dynamic partitions](https://source.android.com/docs/core/ota/dynamic_partitions/implement)
- [AOSP: Android Verified Boot](https://source.android.com/docs/security/features/verifiedboot/avb)
- [payload-dumper on PyPI](https://pypi.org/project/payload-dumper/)
