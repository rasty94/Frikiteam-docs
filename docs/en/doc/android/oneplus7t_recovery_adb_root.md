---
title: "LineageOS recovery with ADB root: repacking the ramdisk"
description: "How to modify the LineageOS 24.0 recovery of a OnePlus 7T to get in over ADB without touching the phone: the v2 boot image header, the LZ4 and cpio ramdisk, the full script and formatting /data as ext4."
keywords: "lineageos recovery, adb root, recovery.img, boot image header v2, ramdisk, lz4, cpio, prop.default, ro.debuggable, hotdogb, oneplus 7t, mke2fs, userdata ext4, sideload"
tags: ['linux', 'docker', 'troubleshooting']
updated: 2026-12-08
difficulty: advanced
estimated_time: 23 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "Unlocked bootloader"
  - "Docker, `adb` and `fastboot` on the computer"
  - "The container from the ADB without a screen page"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# LineageOS recovery with ADB root: repacking the ramdisk

## The problem

Leaving ADB open in the system, as [ADB without a screen](oneplus7t_adb_sin_pantalla.md) explains, covers day-to-day use. It does not cover the day the system fails to boot, or the day `/data` has to be formatted or a zip installed. That is what the recovery is for, and the LineageOS recovery is driven with the volume buttons while looking at a menu on the screen.

With a broken screen the recovery also has to boot with ADB open, and with root, which is what allows formatting partitions from a shell. The recovery does not sit in a partition with a filesystem: it is a boot image with a kernel and a ramdisk. It has to be taken apart, two properties changed inside the ramdisk, and put back together without changing size.

!!! info "What has been tested and what has not"
    The script was run again on 8 December 2026 against the `recovery.img` of the `24.0-20261204-NIGHTLY` build for `hotdogb`. The figures on this page come from that run, and the resulting image was taken apart again to check every field.

    Flashing and using the recovery have been done on a single European OnePlus 7T (HD1903). The project notes do not keep the literal command it was flashed with; the one shown is from the LineageOS installation guide.

!!! warning "Passwordless root over the cable"
    With this recovery, whoever plugs in a cable and reboots the phone into recovery mode gets a root shell. It is the safety net of a phone that lives at home, not a setup for a daily-use phone.

## 📋 Table of Contents

- [What the original recovery ships](#what-the-original-recovery-ships)
- [Anatomy of recovery.img](#anatomy-of-recoveryimg)
- [The script](#the-script)
- [Checking the image before flashing it](#checking-the-image-before-flashing-it)
- [Flashing it](#flashing-it)
- [What it is for afterwards](#what-it-is-for-afterwards)
- [Troubleshooting](#troubleshooting)
- [Best practices](#best-practices)
- [References](#references)

## What the original recovery ships

Inside the ramdisk there is a `prop.default` file with the boot properties. On this build it has:

| Property | Original value | Modified value |
|---|---|---|
| `ro.secure` | `1` | `1` (untouched) |
| `ro.debuggable` | `0` | `1` |
| `ro.adb.secure` | `1` | `0` |

In addition, the root of the ramdisk has an `adb_keys` symbolic link pointing to `/product/etc/security/adb_keys`, a file that does not exist. The script creates it with the computer's public key.

The recovery's `init.rc` defines the `adbd` service as disabled and starts it when the USB mode becomes `adb`. It also restarts `adbd` when `service.adb.root` is 1, which is what `adb root` does, and that is only allowed on a debuggable build. Hence the change that matters is `ro.debuggable=1`.

!!! note "This is different from the system"
    In `system`, `ro.debuggable=1` breaks the boot of this build. In the recovery it does not: it is a different image, with its own ramdisk and its own properties.

## Anatomy of recovery.img

The image uses version 2 of the Android boot header. These are the fields the script reads and their values in this image:

| Offset | Field | Value |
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

After the header come the pieces, each aligned to 4096-byte pages:

```text
┌──────────┬────────┬─────────┬───────────────┬─────┬─────────┐
│ header   │ kernel │ ramdisk │ recovery_dtbo │ dtb │ padding │
│ 1 page   │        │         │               │     │ (zeros) │
└──────────┴────────┴─────────┴───────────────┴─────┴─────────┘
```

The whole file is 100 663 296 bytes (96 MiB), which is the size of the partition. The ramdisk is a `cpio` archive in `newc` format compressed with LZ4 in its legacy format; it starts with the bytes `02 21 4c 18`.

Since the ramdisk changes size, everything after it shifts. That is why two header fields have to be corrected: `ramdisk_size` and `recovery_dtbo_offset`.

## The script

It uses the same container as [ADB without a screen](oneplus7t_adb_sin_pantalla.md#the-environment-a-container-with-four-tools), this time without privileges, because nothing gets mounted. It starts from `base/recovery.img`, the recovery downloaded alongside the LineageOS zip.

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

The four steps:

1. **Split.** It reads the header and separates the header page, the kernel, the ramdisk and the tail (`recovery_dtbo` plus `dtb`).
2. **Modify the ramdisk.** It decompresses it, changes the two properties in `prop.default` and adds the key at `product/etc/security/adb_keys`.
3. **Repack.** `cpio` in `newc` format and `lz4 -l`, which produces the legacy format the kernel expects. The files are sorted so the result is reproducible.
4. **Reassemble.** It writes the new ramdisk size at offset 16 and the new `recovery_dtbo` offset at 1636, concatenates the pieces and pads with zeros up to the original size. If the result does not fit, it stops with an error instead of producing an image larger than the partition.

The output:

```text
Extracted: ksize=49111064, rsize=18968602, psize=4096, tail_useful=12271616
/tmp/rec_patch/ramdisk_new.lz4: LZ4 compressed data (v0.1-v0.9)
Built out/recovery.img: rsize_new=19014807, tail_off_new=68136960, total=100663296
```

The ramdisk grows by 46 205 bytes and the tail moves from 68 091 904 to 68 136 960.

!!! note "What the script takes for granted"
    That the header is version 2, that there is no second stage (`second_size` is 0) and that the ramdisk is legacy LZ4. It does not recompute the header's `id` field either, which is a digest of the contents. On this phone, with the bootloader unlocked, the image boots like that. On another model it is worth checking those three assumptions before using it.

## Checking the image before flashing it

Reading the generated image back and comparing it with the original:

- The kernel is byte-for-byte identical.
- The tail (`recovery_dtbo` and `dtb`) is identical, only shifted.
- Four bytes change in the header: the three of the new `ramdisk_size` (offsets 16 to 18) and one of the new `recovery_dtbo_offset` (1637).
- The ramdisk goes from 595 to 598 entries: the `product/etc` and `product/etc/security` directories, and the `adb_keys` file.
- In `prop.default`, lines 73 (`ro.debuggable`) and 639 (`ro.adb.secure`) change.

A quick check that can be repeated is to look at the header with Python:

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

On the modified image it returns `ramdisk 19014807`, `recovery_dtbo_offset 68136960` and `total 100663296`.

## Flashing it

The recovery is a physical partition, so it is flashed from the bootloader:

```bash
adb reboot bootloader
fastboot flash recovery out/recovery.img
```

Keep `base/recovery.img` untouched. Should the modified image fail to boot, the bootloader still answers to `fastboot` and flashing the original is enough.

## What it is for afterwards

To get in:

```bash
adb reboot recovery
adb devices        # the phone shows up in the "recovery" state
adb shell
```

According to the project notes, the shell comes in as root already. If it did not, `adb root` gets it, because the modified recovery is debuggable.

### Formatting /data as ext4

This is the case that justifies all of it. On this model, LineageOS 24.0 mounts `userdata` as ext4. The image's own `recovery.fstab` says so:

```text
/dev/block/by-name/metadata              /metadata  ext4  noatime,nosuid,nodev,discard  ...
/dev/block/bootdevice/by-name/userdata   /data      ext4  noatime,nosuid,nodev,barrier=1,noauto_da_alloc,discard,inlinecrypt  ...
```

`fastboot -w` formats as f2fs, and with that format the system does not mount `/data`. From the recovery shell:

!!! danger "It erases everything on the phone"
    These two commands destroy the whole of `/data`, without asking. And afterwards do not create anything inside before the first boot: creating `/data/misc` by hand clashes with file-based encryption and the boot fails with `set_policy_failed:/data/misc`.

```bash
mke2fs -t ext4 -F -b 4096 /dev/block/by-name/metadata
mke2fs -t ext4 -F -b 4096 -O encrypt,quota,verity /dev/block/bootdevice/by-name/userdata
```


### Installing a zip

```bash
adb reboot sideload
adb sideload package.zip
```

If the package is not signed by LineageOS, the recovery asks for confirmation on the screen. ADB does not get you past that: on this phone it is accepted blind with one press of volume down and one of power.

### Entering fastbootd

The logical partitions (`product`, `system_ext`) are flashed from fastbootd, which is part of the recovery. `adb reboot fastboot` gets there without touching a button.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| The script ends with «Imagen demasiado grande» (image too large) | The new ramdisk does not fit in the room the partition leaves | Review what was added to the ramdisk. With the key and the two properties there are about 19 MB to spare |
| The recovery does not boot after flashing | One of the script's assumptions does not hold for that image | Flash `base/recovery.img` from the bootloader and check the header version |
| `adb devices` shows `unauthorized` in the recovery | The original image was flashed, not the modified one | Check `ro.adb.secure` in the image's `prop.default` and flash again |
| The system does not mount `/data` after formatting | It was formatted with `fastboot -w`, as f2fs | Format `metadata` and `userdata` as ext4 from the recovery |
| Boot fails with `set_policy_failed:/data/misc` | Something was created in `/data` before the first boot | Format again and boot without touching `/data` |
| `lz4` does not recognise the ramdisk | That image's ramdisk uses another compression | Look at the first bytes of the ramdisk; this script only works for legacy LZ4 |

## Best practices

- **Flash the modified recovery before anything else.** It is what lets you fix the rest without a screen.
- **Keep the original** next to the modified one.
- **Check the header** of the generated image before flashing it.
- **Regenerate it with every build.** The recovery is downloaded with the zip and must match the same version.
- **Do not leave it on a phone that leaves the house.**

## References

- [Full walkthrough: a OnePlus 7T with a broken screen as a home server](oneplus7t_servidor_domestico.md)
- [ADB without a screen: patching product and system_ext](oneplus7t_adb_sin_pantalla.md)
- [AOSP: boot image header](https://source.android.com/docs/core/architecture/bootloader/boot-image-header)
- [`adbd`: privileges and authorisation (`daemon/main.cpp`)](https://android.googlesource.com/platform/packages/modules/adb/+/refs/heads/main/daemon/main.cpp)
- [AOSP: fastboot in userspace (fastbootd)](https://source.android.com/docs/core/architecture/bootloader/fastbootd)
- [Installing LineageOS on `hotdogb`](https://wiki.lineageos.org/devices/hotdogb/install/)
