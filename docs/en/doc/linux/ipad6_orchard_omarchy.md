---
title: "Orchard and Omarchy A on an iPad 6: installing and booting Linux with checkm8"
description: "The commands to install Omarchy A on an iPad 6 Wi-Fi with Orchard from a Mac, boot it every time, get in over SSH or the serial console and update it, with what fails and what has not been tested."
keywords: "orchard, omarchy a, ipad 6, ipad7,5, j71b, checkm8, pongoos, m1n1, orchard install, orchard launch, dfu, ipados dual-boot, apfs"
tags: ['linux', 'troubleshooting']
updated: 2026-12-11
difficulty: advanced
estimated_time: 10 min
category: Linux
status: published
last_reviewed: 2026-12-11
prerequisites:
  - "A compatible iPad, with iPadOS on, unlocked and trusted"
  - "A Mac or a Linux machine with `curl` and a USB data cable"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Orchard and Omarchy A on an iPad 6: installing and booting Linux with checkm8

## The problem

You want Linux on an iPad without losing iPadOS and there is no ISO to boot: Apple does not accept an unsigned image, the space has to be taken out of APFS and every cold boot goes through a computer. This page collects the commands I used on an iPad 6 Wi-Fi, so that the route, told in [Linux on an iPad 6](linux_en_un_ipad_6.md), can be repeated.

!!! info "What is tested and what is not"
    - **Tested on my machine:** iPad 6 Wi-Fi (`iPad7,5`, board `j71b`) with iPadOS 17.7.11, from a MacBook Pro with an M3 Pro, with Orchard 0.4.13 and Omarchy A 0.5.0 (`stable`). The install finished and `orchard devices` showed the system installed. I booted and got in over SSH and over the serial console with basic use; DFU, the IP and the access commands are the ones in my notes.
    - **Copied from Orchard's documentation, not repeated:** installing Orchard with `curl`, the `orchard install` and `orchard launch` options I explain and DFU on other models.
    - **Not measured:** performance, battery, touch and any use beyond booting and logging in.

!!! warning "It is an install on the internal storage"
    Orchard splits iPadOS to make room and erases whatever is behind it before installing. Back up the iPad first. And do not publish the device's ECID, UDID or serial number.

## 📋 Table of Contents

- [How it boots](#how-it-boots)
- [Requirements](#requirements)
- [Install Orchard](#install-orchard)
- [Make room and install](#make-room-and-install)
- [Boot Linux each time](#boot-linux-each-time)
- [Get into the iPad](#get-into-the-ipad)
- [Update](#update)
- [Troubleshooting](#troubleshooting)
- [Best practices](#best-practices)
- [References](#references)

## How it boots

```text
Mac ── checkm8 ── PongoOS ── m1n1 ── Linux kernel (in the iPad's RAM)
```

The A10 Fusion has the checkm8 ROM flaw. With it, the Mac pushes PongoOS over USB and PongoOS loads m1n1, which boots the Linux kernel from the boot partition the installer leaves next to iPadOS. It is a *tethered* boot: every cold start goes through `orchard launch`. According to the project's documentation, the installer writes two partitions beside iPadOS, a FAT32 boot partition and the Omarchy A root in ext4, and it does not touch APFS or any partition its plan does not name.

## Requirements

- **iPad:** per the project's website, an iPad 6 Wi-Fi needs iPadOS 16 or later. Mine was on 17.7.11.
- **Computer:** macOS or Linux. On macOS, `Orchard.app` in `~/Applications` and `orchard` in `~/.local/bin`.
- **USB data cable.** I used a USB-A to Lightning one. From the MacBook I tried a USB-C hub and a plain adapter: the hub gave me incompatibilities and the plain adapter worked best.
- **Space:** the installer asks for at least 10 GB free behind iPadOS (plus a 512 MiB boot partition). With iPadOS 17.7.10 and about 22 GB used, APFS would not give them up; after restoring to factory state on 17.7.11 I could reserve 16 GB.

## Install Orchard

This is the command from Orchard's documentation. Read it before running it, because it is a `curl | sh`:

```bash
curl -fsSL https://github.com/OrchardLinux/tools/releases/latest/download/install.sh | sh
```

With the iPad connected, unlocked and trusted:

```bash
orchard doctor          # what this computer has and lacks
orchard devices         # lists the devices and their mode
```

## Make room and install

The install does two things: it shrinks the iPadOS container (the split) and then it writes Omarchy A. I started from the `Orchard.app` window, but it got stuck and I finished from the terminal with this command, which is the one in my notes:

```bash
orchard install omarchy-a --channel stable --no-split --yes --ssh --ios 17.7.11
```

- `--channel stable` picks the latest stable release (`edge` is the development one).
- `--no-split` installs into the split that already exists; with `--split GB` the installer would shrink iPadOS first.
- `--yes` answers the confirmation questions.
- `--ssh` lets this computer sign in over SSH with its keys.
- `--ios 17.7.11`: the value is the one Orchard's own app proposes; I did not find it explained in the pages of the documentation I read.

The install asks for the user's password (8 characters or more) and a 6-digit lock-screen PIN. It took me 2 min 29 s and ended with `Omarchy A is ready`. The state shows with:

```bash
orchard devices         # Mode: linux · System: installed · Product: Omarchy
```

## Boot Linux each time

Turning the iPad on without the computer boots iPadOS. For Linux:

1. Connect the iPad to the Mac, with iPadOS on.
2. Enter DFU mode. On the iPad 6, per my notes: hold **Power + Home** until the screen goes off and 3 s more, release **Power** and keep holding **Home** for about 10 s until the screen is black. On another model the combination changes.
3. Launch the system:

```bash
orchard launch
```

With more than one system installed it lists the boot entries and asks for one; `--list` shows them without booting any.

## Get into the iPad

With the cable connected, over SSH (the IP is the one the USB network sets) or over the serial console:

```bash
ssh tablet@172.16.42.1
screen /dev/cu.usbmodem* 115200
```

`tablet` is the user I created; yours is whatever you set during the install.

## Update

From the desktop, **Update > Omarchy**, and for the channel **Update > Channel**. From the terminal, inside the iPad:

```bash
omarchy-channel-set stable   # stable releases only
omarchy-channel-set edge     # continuous development
passwd                       # change the install's password
```

## Troubleshooting

| Symptom | Likely cause | What I did |
|---|---|---|
| APFS will not give up the 10 GB minimum | iPadOS 17.7.10 with about 22 GB in use | Restore to factory state on iPadOS 17.7.11 and try again |
| Installing from `recovery`, the USB restart falls back to `recovery` | When trying to leave only Linux, with a USB-C hub. I put it down to incompatibilities with the hub and to bugs in the process | Restore iPadOS, use a plain adapter and start from iPadOS turned on |
| The app stays on `Still downloading Omarchy A: 0%` and **Install** does not respond | The download was cancelled when switching from `Edge` to `Stable` | Close the app without restarting the iPad and use `orchard install` from the terminal |
| An install is interrupted | A cut halfway | Per the documentation, run `orchard install` again: it inspects the disk and offers to reuse what the interrupted run left |

## Best practices

- Change the install's password and PIN as soon as you get in.
- Do not paste the ECID, UDID or serial number into a forum.
- Back up the iPad before splitting the storage. It is a proof of concept: if the iPad matters to you, do not do it.
- If USB gives you trouble, try another cable and a plain adapter before a hub.
- Allow about an hour for the storage split.
- A *tethered* system means it is no good for something that has to come back on its own after a power cut.

## References

- [Linux on an iPad 6: Omarchy A dual-booting with iPadOS](linux_en_un_ipad_6.md)
- [Orchard Linux](https://orchardlinux.org/)
- [OrchardLinux/tools: README](https://github.com/OrchardLinux/tools)
- [Orchard: `install`](https://github.com/OrchardLinux/tools/blob/main/docs/install.md)
- [Orchard: `launch`](https://github.com/OrchardLinux/tools/blob/main/docs/launch.md)
- [How Omarchy A works](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md)
