---
title: "A OnePlus 7T with a broken screen as a home server"
description: "The whole journey of turning a OnePlus 7T with a broken screen into a home server: scrcpy, unlocking the bootloader blind, LineageOS 24.0, ADB without a screen and Homedroid with SSH, Caddy and MCP."
keywords: "oneplus 7t, hotdogb, lineageos 24.0, broken screen, scrcpy, adb, fastboot, bootloader, homedroid, home server, headless android, homelab"
tags: ['linux', 'troubleshooting', 'migration']
updated: 2026-12-08
difficulty: advanced
estimated_time: 14 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "Comfortable with the terminal, `adb` and `fastboot`"
  - "An Android phone with an unlockable bootloader and a USB data cable"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# A OnePlus 7T with a broken screen as a home server

## The problem

Years ago I broke the screen of my OnePlus 7T while training at the gym. The panel went black and the touch layer only responds in part. Inside, it is still a Snapdragon 855+ with 8 GB of RAM, Wi-Fi and its own battery: more than enough hardware for small services.

That is what I want to give it: dynamic DNS, an ad-blocking DNS, a simple web server. The hardware was never the obstacle. The obstacle is that almost everything you have to do to get there (unlock the bootloader, replace the system, enable debugging) assumes you can see the screen and touch it. This article tells how it is done when you can't.

!!! warning "One phone and one build"
    Everything here was done on a single European OnePlus 7T (HD1903, `hotdogb` in LineageOS) with the `24.0-20261204-NIGHTLY` build. What fails here may not fail on another build, and the other way round. This is the journey; the scripts and the detail of each patch are in separate technical pages, linked from each section.

## 📋 Table of Contents

- [How it ends up](#how-it-ends-up)
- [Working without seeing](#working-without-seeing)
- [Unlocking blind](#unlocking-blind)
- [The external screen, again](#the-external-screen-again)
- [LineageOS 24.0 and the video that disappears](#lineageos-240-and-the-video-that-disappears)
- [Putting the access inside the images](#putting-the-access-inside-the-images)
- [What went wrong along the way](#what-went-wrong-along-the-way)
- [Homedroid: the server](#homedroid-the-server)
- [Ready to live plugged in](#ready-to-live-plugged-in)
- [What it costs](#what-it-costs)
- [What comes next](#what-comes-next)
- [References](#references)

## How it ends up

Before the journey, the result, so you can decide whether to keep reading:

- The phone lives plugged in, with no SIM, in airplane mode and with Wi-Fi on.
- It runs LineageOS 24.0 (Android 17) and Homedroid 1.0.0, which keeps an SSH server and a Caddy web server running.
- The battery never charges past 80%.
- It is managed over SSH and, when the interface has to be seen, over ADB with `scrcpy`. The phone's own screen is not used for anything.
- At idle, the CPU sits at around 0.7%, at about 31 °C, with the battery at about 25 °C and some 4.4 GB of RAM free out of 7.26 GB usable.

## Working without seeing

The hardest part of the whole project was not any command: it was enabling features on the phone without being able to see it. Every step that a tutorial writes as "tap here" becomes a problem of its own.

The first wall came up before I had touched anything. On OxygenOS 11 USB debugging was enabled, but my computer was not authorised. The first time a computer connects over ADB, Android asks on the screen whether you trust it, and until you accept there is no `adb shell` and nothing that relies on it.

I first tried a USB-C to HDMI adapter and a monitor. I could see the prompt, but I could not accept it: with the touch layer broken, the button did not respond. I ended up connecting an external touchscreen over USB-C, and with it I finally accepted.

![The external touchscreen showing the OnePlus 7T's file manager](oneplus7t-pantalla-externa.jpg){width=50%}

*The external touchscreen over USB-C, on OxygenOS 11: with it I authorised the computer for ADB.*

With the computer authorised, [scrcpy](https://github.com/Genymobile/scrcpy) worked: it brings the phone's screen into a window on the computer and sends the mouse and keyboard back:

```bash
scrcpy --stay-awake --turn-screen-off --no-audio
```

With that window I did three things before breaking anything:

1. **Make room.** I uninstalled 88 apps and went from 17 GB free to 57 GB, which the update to Android 12 needed.
2. **Copy.** The whole internal storage to an external SSD: 11,376 files, 27.8 GB. This step is not optional, because unlocking the bootloader wipes the entire phone.
3. **Update.** The official OTA to OxygenOS 12, because on this model LineageOS is installed on top of the Android 12 firmware.

## Unlocking blind

The bootloader unlock is requested from the computer:

```bash
fastboot flashing unlock
```

But it is confirmed on the phone, in a menu you move through with the volume buttons and accept with the power button. In bootloader mode there is no Android running, so `scrcpy` is no help: the menu is there and you cannot see it. I confirmed it blind, with one press of volume down and one of power.

It worked, and it brought the next problem. Unlocking wipes `/data`, and USB debugging goes with it. I was left with a freshly wiped phone, sitting on the welcome wizard, with a black screen and no ADB.

## The external screen, again

I went back to the external touchscreen, now on OxygenOS 12, and with it I redid what the wipe had taken away:

1. Enable developer options.
2. Enable wireless debugging and pair the computer with `adb pair` over Wi-Fi.
3. From there, get ADB access back over the USB cable.

With ADB back, I could install LineageOS.

## LineageOS 24.0 and the video that disappears

The installation itself was the most conventional part. `boot`, `dtbo`, `vbmeta` (with `--disable-verity --disable-verification`) and `recovery` are flashed with `fastboot`; then, from the recovery, the LineageOS zip is sent with `adb sideload`. On top I installed NikGapps Core, the minimal Google services package, also by `sideload` and with another blind confirmation: the recovery asks whether you accept a package that does not carry its signature.

The surprise came at boot. On LineageOS 24.0, at least on this build and this phone, video output over USB-C shows no picture. The external screen that had saved me twice on OxygenOS was no longer any use.

That changes the rules. If anything wiped `/data` again, I would be without ADB once more and, this time, with no way to get it back from outside.

## Putting the access inside the images

The way out was for the phone to boot with ADB already open to my computer, without anyone having to accept anything on a screen. That is not something you configure: you build it. You have to extract the partitions from the LineageOS zip, modify them and flash the modified ones. I did it in a Docker container with Ubuntu 24.04 and four tools: `payload-dumper`, `e2fsprogs`, `lz4` and `cpio`.

I touched three images:

| Image | What changes | What for |
|---|---|---|
| **product** | My computer's ADB public key in `/product/etc/security/adb_keys`, and three properties: `persist.sys.usb.config=mtp,adb`, `ro.setupwizard.mode=DISABLED` and `ro.adb.secure=0` | So the system boots with ADB enabled, my computer already authorised and no welcome wizard |
| **system_ext** | `ro.adb.secure=0` | On LineageOS 24.0, the `ro.adb.secure=1` that wins comes from this partition; changing it only in `product` was not enough |
| **recovery** | `ro.adb.secure=0`, `ro.debuggable=1` and the same key, inside the ramdisk | Root ADB in the recovery without pressing a button. It is the safety net if the system does not boot |

The detail of each change and the full scripts are in [ADB without a screen: patching product and system_ext](oneplus7t_adb_sin_pantalla.md) and in [Recovery with ADB root](oneplus7t_recovery_adb_root.md).

It did not work the first time.

## What went wrong along the way

| Stumble | Cause | Fix |
|---|---|---|
| Boot loop | I had set `ro.debuggable=1` in `system`. On Android 17 that breaks the boot | Leave `system` alone. `ro.debuggable=1` goes only in the recovery |
| With a freshly wiped `/data`, USB came up as MTP only, without ADB | The USB mode the system picks at boot (`sys.usb.configfs=2`) did not bring ADB up | An `init` file in `product` that, once boot completes, switches to `sys.usb.configfs=1` and enables ADB |
| `/data` in the wrong format | `fastboot -w` formats it as f2fs, and LineageOS 24.0 mounts `userdata` as ext4 on this model | Format `userdata` and `metadata` as ext4 from the recovery |
| `set_policy_failed:/data/misc` error | Creating `/data/misc` by hand before the first boot clashes with file-based encryption | Create nothing in `/data` before the first boot |
| It boots, but with no launcher and no navigation buttons | With the wizard skipped, Android is left with `device_provisioned=0` and `user_setup_complete=0` | Mark the phone as set up over ADB |

The last one has a short fix, and it is stored in `/data`:

```bash
adb shell settings put global device_provisioned 1
adb shell settings put secure user_setup_complete 1
adb shell settings put global development_settings_enabled 1
adb shell settings put global adb_enabled 1
adb shell pm disable-user --user 0 org.lineageos.setupwizard
```

## Homedroid: the server

With Android booting on its own and ADB stable, what was missing was the point of it all: the server. I chose [Homedroid](https://github.com/sudiptacmd/homedroid), a free application (GPL-3.0) that turns an Android phone into a home server without root and without Termux. You install one APK, start it, and it offers a web dashboard from which you enable modules. Linux applications run in Alpine under proot.

I chose it because it simplifies the whole process: instead of setting up and watching every service by hand, there is a supervisor that starts them, restarts them if they fall and keeps their logs. What I did:

1. Install version 1.0.0 with `adb install`.
2. Check that Android has it excluded from battery saving, so it is not put to sleep.
3. Check the two base services: `sshd` and `caddy` running, with zero restarts. Homedroid's SSH accepts public keys only.
4. Turn on its MCP server, which is off by default and has its own token. I checked that it answers and that three tools work: `get_status`, `list_services` and `get_service_logs`. If MCP is new to you, I cover it in [MCP and FastMCP](../ai/mcp_fastmcp.md).

![Homedroid web dashboard on the OnePlus 7T: CPU load, temperature, battery, memory, storage and the two services running](oneplus7t-homedroid-panel.png)

*The Homedroid dashboard with the phone at idle and the two services running. The local network address is masked.*

There is a second reason for choosing it. It is a project that is growing fast (1.0.0 came out on 6 December 2026 and 1.1.0 two days later) and I want to start contributing from [my fork](https://github.com/rasty94/homedroid).

## Ready to live plugged in

A phone is not designed to spend years connected to the charger. These are the settings I changed:

- **Charging limited to 80%.** A battery at 100% and plugged in all day degrades and can swell. Homedroid warns that it cannot limit charging without root. LineageOS can: it ships a charging control, and I left it with a fixed limit of 80%.
- **Airplane mode with Wi-Fi.** There is no SIM, so the mobile radio is not needed.
- **LineageOS updater disabled.** An automatic update would overwrite the modified images and leave me without access. That has a cost, which I cover below.
- **Out with what is not needed.** The Seedvault backup, the Twelve player, calendar and contacts sync, and cell broadcast alerts.
- **Animations at zero**, so the interface feels smoother over `scrcpy`.

The commands for each setting are in [Android plugged in 24/7](oneplus7t_ajustes_24x7.md).

## What it costs

This setup trades security for convenience, and it is best said plainly:

- **ADB without authorisation.** With `ro.adb.secure=0`, anyone who plugs in a USB cable gets a shell on the phone. In the recovery, as root too.
- **Unlocked bootloader and verification disabled.** Nothing checks that the system that boots is the one it should be.
- **No automatic updates.** Security patches become manual work: download the new build, modify the images again and flash them.

I accept it because this is a freshly wiped phone, with no SIM, that lives plugged in at home. I would not do it with a phone that leaves the house.

## What comes next

- **The services.** Dynamic DNS, ad-blocking DNS and a simple web server. I have not deployed them yet. Homedroid has modules for them, with a limit I already know from its documentation: an application without root cannot open port 53, so its AdGuard Home answers on 1053. I cover DNS at home in [Self-hosted DNS](../networking/dns_selfhosted.md).
- **Contributing to Homedroid** from my fork.

## References

- [ADB without a screen: patching product and system_ext](oneplus7t_adb_sin_pantalla.md)
- [LineageOS recovery with ADB root](oneplus7t_recovery_adb_root.md)
- [Android plugged in 24/7: the ADB settings](oneplus7t_ajustes_24x7.md)
- [LineageOS for the OnePlus 7T (`hotdogb`)](https://wiki.lineageos.org/devices/hotdogb/)
- [LineageOS downloads for `hotdogb`](https://download.lineageos.org/devices/hotdogb)
- [Homedroid](https://github.com/sudiptacmd/homedroid)
- [My Homedroid fork](https://github.com/rasty94/homedroid)
- [scrcpy](https://github.com/Genymobile/scrcpy)
- [NikGapps](https://nikgapps.com/)
