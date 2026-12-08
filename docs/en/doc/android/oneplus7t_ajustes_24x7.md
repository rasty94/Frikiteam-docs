---
title: "Android plugged in 24/7: the ADB settings of a phone turned server"
description: "The settings that leave a OnePlus 7T running LineageOS 24.0 ready to live plugged in as a server, all over ADB: finishing the first boot without the wizard, charge limited to 80%, airplane mode with Wi-Fi, disabled apps, Homedroid and scrcpy."
keywords: "android server 24/7, lineageos charging control, charge limit 80, adb settings put, airplane mode wifi, pm disable-user, device_provisioned, scrcpy, homedroid, doze, oneplus 7t, hotdogb"
tags: ['linux', 'best-practices', 'troubleshooting']
updated: 2026-12-08
difficulty: intermediate
estimated_time: 14 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "An Android with ADB reachable without using the screen"
  - "`adb` and `scrcpy` on the computer"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Android plugged in 24/7: the ADB settings of a phone turned server

## The problem

A phone is designed to live in a pocket: it charges to 100%, looks for signal, syncs accounts, updates itself and puts to sleep the apps you do not use. As a home server it lives plugged in, with no SIM and nobody looking at it, and almost all of that is either unnecessary or in the way. A battery at 100% and connected all day, on top of that, degrades and can swell.

Here there is an extra difficulty: the screen is broken, so no setting can be changed from the interface. Everything on this page is done over ADB, with the access left open by [ADB without a screen](oneplus7t_adb_sin_pantalla.md) and [Recovery with ADB root](oneplus7t_recovery_adb_root.md).

!!! info "What has been tested and what has not"
    The values are the ones in the project notes, taken with the OnePlus 7T (LineageOS `24.0-20261204-NIGHTLY`) up and running.

    The generic Android commands (airplane mode, Wi-Fi, apps, animations, battery-saving allowlist) were tried again on 8 December 2026 on an emulator with Android 15, not on the OnePlus. The charging control ones are specific to LineageOS: their syntax comes from the LineageOS 24.0 code, the notes do not keep the literal command, and they have not been run again.

## 📋 Table of Contents

- [Finishing the first boot](#finishing-the-first-boot)
- [Limiting the charge to 80%](#limiting-the-charge-to-80)
- [Airplane mode with Wi-Fi](#airplane-mode-with-wi-fi)
- [What gets disabled](#what-gets-disabled)
- [Animations down to zero](#animations-down-to-zero)
- [Homedroid, without Android putting it to sleep](#homedroid-without-android-putting-it-to-sleep)
- [Seeing the interface with scrcpy](#seeing-the-interface-with-scrcpy)
- [Checking that everything is still in place](#checking-that-everything-is-still-in-place)
- [Troubleshooting](#troubleshooting)
- [Best practices](#best-practices)
- [References](#references)

## Finishing the first boot

The modified images carry `ro.setupwizard.mode=DISABLED` so the setup wizard never shows up. It has a side effect: the wizard is what marks the phone as set up. Without it, Android stays at `device_provisioned=0` and `user_setup_complete=0`, and with those values it shows neither the launcher nor the navigation buttons.

It is marked by hand, once. It is stored in `/data`:

```bash
adb shell settings put global device_provisioned 1
adb shell settings put secure user_setup_complete 1
adb shell settings put global development_settings_enabled 1
adb shell settings put global adb_enabled 1
adb shell pm disable-user --user 0 org.lineageos.setupwizard
```

The first two lines are the fix. The third and fourth leave developer options and USB debugging enabled in the settings as well. The last one disables the wizard, so it does not try again.

## Limiting the charge to 80%

LineageOS ships a charging control that an app without root cannot offer. It is driven by three settings in LineageOS's own provider (`content://lineagesettings/system`), and this is how they were left on this phone:

| Setting | Value | Meaning |
|---|---|---|
| `charging_control_enabled` | `1` | Charging control on |
| `charging_control_mode` | `3` | Fixed limit mode |
| `charging_control_charging_limit` | `80` | Percentage at which it stops charging |

The modes, according to the LineageOS code: `1` is automatic, `2` is manual and `3` is limit.

The LineageOS `settings` command accepts the `--lineage` option to read and write in that provider:

```bash
adb shell settings put --lineage system charging_control_enabled 1
adb shell settings put --lineage system charging_control_mode 3
adb shell settings put --lineage system charging_control_charging_limit 80
```

And to read them:

```bash
adb shell settings get --lineage system charging_control_enabled
adb shell settings get --lineage system charging_control_mode
adb shell settings get --lineage system charging_control_charging_limit
adb shell dumpsys battery
```

!!! warning "Check that the limit is actually enforced"
    Having the three settings written does not guarantee the phone stops charging: it depends on the device supporting charging control. The real test is to leave it plugged in and look at `level` in `dumpsys battery` after a few hours.

## Airplane mode with Wi-Fi

With no SIM, the mobile radio only wastes power. The phone is left in airplane mode with Wi-Fi on:

```bash
adb shell cmd connectivity airplane-mode enable
adb shell svc wifi enable
```

The state can be read in two settings:

```bash
adb shell settings get global airplane_mode_on   # 1
adb shell settings get global wifi_on            # 2
```

The order matters. Turning airplane mode on switches Wi-Fi off and `wifi_on` becomes `3`; turning Wi-Fi on afterwards leaves it at `2`. That `2` is not a mistake: in the Android code it means "Wi-Fi on with airplane mode active".

To add a Wi-Fi network without touching the screen:

```bash
adb shell cmd wifi add-network "NETWORK_NAME" wpa2 "PASSWORD"
adb shell cmd wifi list-networks
```

The security type can be `open`, `owe`, `wpa2`, `wpa3` or `wep`. Bluetooth and NFC were left as they were.

## What gets disabled

Six packages, with `pm disable-user`. Nothing is uninstalled, so it can be undone.

| Package | What it is | Why it goes |
|---|---|---|
| `org.lineageos.updater` | The LineageOS updater | An update would write the modified partitions again and close ADB |
| `com.stevesoltys.seedvault` | The Seedvault backup | There is no user data to back up |
| `org.lineageos.twelve` | The music player | Not used |
| `com.google.android.syncadapters.calendar` | Calendar sync | There is no account |
| `com.google.android.syncadapters.contacts` | Contacts sync | There is no account |
| `com.android.cellbroadcastreceiver.module` | Cell broadcast alerts | Without a SIM they never arrive |

```bash
for p in \
  org.lineageos.updater \
  com.stevesoltys.seedvault \
  org.lineageos.twelve \
  com.google.android.syncadapters.calendar \
  com.google.android.syncadapters.contacts \
  com.android.cellbroadcastreceiver.module
do
  adb shell pm disable-user --user 0 "$p"
done

# List of disabled packages
adb shell pm list packages -d
```

To bring one back: `adb shell pm enable <package>`.

!!! warning "Without the updater, security patches are your job"
    Disabling the updater is what keeps the access, and also what leaves the phone without automatic updates. Updating becomes downloading the new build, modifying the images again and flashing them.

## Animations down to zero

It saves nothing noticeable on the server. It makes the interface respond sooner when seen through `scrcpy`:

```bash
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
```

## Homedroid, without Android putting it to sleep

[Homedroid](https://github.com/sudiptacmd/homedroid) is the app that acts as the server: it keeps an SSH server and a Caddy web server running without root. It is installed from the computer, checking the APK's checksum first against the file the project publishes:

```bash
grep arm64-v8a homedroid-SHA256SUMS | shasum -a 256 -c -
adb install homedroid-1.0.0-arm64-v8a.apk
```

A server cannot depend on battery saving. You have to check that the app is on the allowlist of Doze, the mechanism Android uses to put to sleep whatever has been in the background for a while:

```bash
adb shell dumpsys deviceidle whitelist | grep dev.homedroid
```

On this phone it already was. If it does not show up, it is added:

```bash
adb shell dumpsys deviceidle whitelist +dev.homedroid
```

What Homedroid does inside and which services it runs is in [the full walkthrough](oneplus7t_servidor_domestico.md#homedroid-the-server).

## Seeing the interface with scrcpy

For the little that requires looking at the interface, `scrcpy` shows it on the computer. The project's script, with the serial number replaced by a placeholder:

```bash
#!/usr/bin/env bash
set -euo pipefail

# Lanza scrcpy para el OnePlus 7T (pantalla rota: panel apagado y dispositivo despierto).
# Uso:
#   ./scripts/scrcpy.sh                # usa el serial USB por defecto
#   ./scripts/scrcpy.sh <serial o IP>  # o cualquier serial/IP pasado como argumento

SERIAL="${1:-TU_SERIAL}"

exec scrcpy -s "$SERIAL" --stay-awake --turn-screen-off --no-audio
```

- `--stay-awake` keeps the phone awake while `scrcpy` is connected and the phone is plugged in.
- `--turn-screen-off` turns off the phone's panel, which cannot be seen anyway.
- `--no-audio` avoids forwarding the sound.

The three options are checked against `scrcpy` 5.0.1. The serial number comes from `adb devices`.

## Checking that everything is still in place

A read-only block to review the state after a reboot or a reinstall:

```bash
adb shell getprop ro.lineage.version
adb shell settings get global device_provisioned
adb shell settings get secure user_setup_complete
adb shell settings get --lineage system charging_control_enabled
adb shell settings get --lineage system charging_control_mode
adb shell settings get --lineage system charging_control_charging_limit
adb shell settings get global airplane_mode_on
adb shell settings get global wifi_on
adb shell pm list packages -d
adb shell dumpsys deviceidle whitelist | grep dev.homedroid
adb shell dumpsys battery
```

The expected values, in order: the LineageOS version, `1`, `1`, `1`, `3`, `80`, `1`, `2`, the six packages in the table plus `org.lineageos.setupwizard`, the Homedroid line and a `level` no higher than 80.

## Troubleshooting

| Symptom | Cause | Fix |
|---|---|---|
| It boots, but with no launcher or navigation buttons | `device_provisioned` and `user_setup_complete` are 0 | The five commands in [Finishing the first boot](#finishing-the-first-boot) |
| The battery climbs to 100% | Charging control is not enabled, or not in limit mode | Read the three settings; they must be `1`, `3` and `80` |
| No Wi-Fi after a reboot | Wi-Fi was not turned on after enabling airplane mode | `adb shell svc wifi enable` over USB and check that `wifi_on` is `2` |
| Homedroid's services stop after a few hours | Android puts the app to sleep | Add it to the Doze allowlist |
| ADB stops answering after an update | The updater has written the original partitions again | Get in through the modified recovery and flash the images again |
| A feature is missing after disabling packages | One of the disabled packages provided it | `adb shell pm enable <package>` |

## Best practices

- **Start with the charge limit.** It is the only setting that protects the hardware.
- **Disable, do not uninstall.** With `pm disable-user` every change is undone with one command.
- **Keep the commands in a script.** If `/data` ever has to be formatted, all these settings are lost and have to be repeated.
- **Review the state after every reboot** with the read-only block.
- **Watch the temperature** during the first weeks. At rest, this phone sits at about 31 °C for the CPU and 25 °C for the battery.

## References

- [Full walkthrough: a OnePlus 7T with a broken screen as a home server](oneplus7t_servidor_domestico.md)
- [ADB without a screen: patching product and system_ext](oneplus7t_adb_sin_pantalla.md)
- [LineageOS recovery with ADB root](oneplus7t_recovery_adb_root.md)
- [LineageOS: charging control modes (`HealthInterface.java`)](https://github.com/LineageOS/android_lineage-sdk/blob/lineage-24.0/sdk/src/java/lineageos/health/HealthInterface.java)
- [Homedroid](https://github.com/sudiptacmd/homedroid)
- [scrcpy](https://github.com/Genymobile/scrcpy)
