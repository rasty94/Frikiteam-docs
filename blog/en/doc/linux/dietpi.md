---
title: "Reinstall your Raspberry Pi without remembering anything, with DietPi"
description: "Write your board's network, SSH key and software into dietpi.txt and the first boot configures itself. With the caveats about logs and backups."
updated: 2026-12-26
---

You have a Raspberry Pi that does one thing, resolving DNS for the house. You set it up one afternoon: standard image, static IP, four packages, a tweak or two to SSH. A year later the SD card starts throwing read errors and, when you reinstall, you find you cannot remember half the steps.

[DietPi](https://dietpi.com/docs/) solves that in a very simple way. It is a trimmed-down Debian, with images for many boards and for x86, where the whole first boot can be written into a text file, `dietpi.txt`, before you insert the card. If you keep that file, reinstalling means flashing, copying it and plugging in.

I use DietPi in the homelab across many installations, both on Raspberry Pi and on x86 virtual machines. It is still Debian, so `apt` and systemd work as usual. [Version 10.10](https://github.com/MichaIng/DietPi/releases/tag/v10.10) came out on 25 December 2026.

## The recipe

Download the image for your board from [dietpi.com](https://dietpi.com/#download) and flash it. Before ejecting the card, open `dietpi.txt`, which on the Raspberry Pi sits on the boot partition, and change these lines:

```bash
# /boot/dietpi.txt (only the lines you change)
AUTO_SETUP_LOCALE=es_ES.UTF-8
AUTO_SETUP_KEYBOARD_LAYOUT=es
AUTO_SETUP_TIMEZONE=Europe/Madrid

AUTO_SETUP_NET_USESTATIC=1
AUTO_SETUP_NET_STATIC_IP=192.168.1.53/24
AUTO_SETUP_NET_STATIC_GATEWAY=192.168.1.1
AUTO_SETUP_NET_STATIC_DNS=9.9.9.9 149.112.112.112
AUTO_SETUP_NET_HOSTNAME=dns01

AUTO_SETUP_GLOBAL_PASSWORD=UnaContraseñaLargaDeVerdad
AUTO_SETUP_SSH_SERVER_INDEX=-2
AUTO_SETUP_SSH_PUBKEY=ssh-ed25519 AAAA... antonio@portatil
SOFTWARE_DISABLE_SSH_PASSWORD_LOGINS=1

AUTO_SETUP_INSTALL_SOFTWARE_ID=adguardhome
AUTO_SETUP_AUTOMATED=1
```

The last block is the one that installs the service. Since version 10.8 programs are requested by name (`adguardhome`, `pihole`, `docker`), so if a tutorial tells you to put a number, it is old. You can list several separated by spaces, and `dietpi-software list` shows them all.

About SSH: DietPi ships Dropbear, which is lighter. If all you need is SFTP, since 10.10 `-3` adds it to Dropbear. With `-2` you ask for OpenSSH, which I would pick if you already have a common configuration for your servers. The key goes to `root` and to the `dietpi` user, and SSH passwords are disabled, so check the key is pasted correctly before booting.

If you set none of this, the machine joins the network with `root` and password `dietpi`. Always change the global password before using automated mode. And keep the file in Git **without it**: fill it in when you copy it to the card.

The `AUTO_SETUP_*` options are read only once. If you edit the file after the first boot, nothing happens: you have to flash again.

## The logs that disappear

DietPi keeps `/var/log` in memory and empties it every hour. It is the main reason an SD card lasts longer with it, and also the reason why one day you will look for yesterday's log and it will not be there. With `AUTO_SETUP_LOGGING_INDEX=-2` they are copied to `/root/log_file_storage` before each flush; with `-3` they go to disk as on plain Debian. For a home DNS I would stick with the default. If you need a real trail, ship the logs to another machine.

## Backups and updates

`dietpi-backup` copies the system with rsync and restores it. Three things are worth knowing before you rely on it. The target must be a Linux filesystem (ext4 or NFS), because permissions are lost on Samba. It stops services while copying, your DNS included. And if your user data is on another disk, it is excluded by default. A copy on a USB stick plugged into the board will not save you from theft or fire either.

Updating involves two different things. `dietpi-update` updates DietPi and does not apply itself; read the release notes before running it. Debian packages go through APT, and if you want to automate security patches only, [unattended-upgrades](unattended_upgrades.md) gives you more control than DietPi's option.

## When I would not use it

On a machine that does ten things you end up mixing what DietPi installed with what you added by hand, and the point is lost. If you already manage everything with Ansible and cloud-init, a clean Debian fits better. For a board or a VM with one or two services, though, I find it the cheapest way to have the installation documented.

The `dietpi.txt` keys are checked against the project's own file, without an installation done for this text.

## Going further

- [The full DietPi page](https://docs.frikiteam.es/en/doc/linux/dietpi/): Wi-Fi, x86 and Proxmox, moving the system to an SSD and common failures.
- [SSH security](ssh_security.md) if you are going to expose that machine.
