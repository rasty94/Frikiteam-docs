---
title: "Linux on an iPad 6: Omarchy A dual-booting with iPadOS"
description: "How I installed Linux (Omarchy A, on Arch Linux ARM) on a 6th-generation iPad without losing iPadOS: what it took, what failed along the way and what it costs to boot."
keywords: "linux on ipad, ipad 6, ipad7,5, omarchy a, orchard, checkm8, ipados dual-boot, arch linux arm, pongoos, m1n1, a10 fusion"
tags: ['linux', 'troubleshooting']
updated: 2026-12-11
difficulty: advanced
estimated_time: 5 min
category: Linux
status: published
last_reviewed: 2026-12-11
prerequisites:
  - "An iPad compatible with checkm8 (A5 to A11) and a USB data cable"
  - "A Mac or a Linux machine and some comfort with the terminal"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Linux on an iPad 6: Omarchy A dual-booting with iPadOS

## The problem

I installed Linux on my 6th-generation iPad and it lives next to iPadOS in the same 32 GB of storage. It works, but it is nothing like installing Linux on a laptop: Apple does not let an unsigned image boot, the space has to be carved out of a file system that does not resize like an ordinary disk, and every boot needs a computer plugged in.

This is the route: what is behind it, what failed on me and what it costs to keep it this way. The commands, step by step, are in [the technical guide](ipad6_orchard_omarchy.md).

!!! warning "One iPad and one computer"
    Everything I describe was done on one iPad 6 Wi-Fi (`iPad7,5`) from a Mac, with Omarchy A 0.5.0 (`stable` channel) and Orchard 0.4.13. The project's website listed a different version as the latest when I looked. This is not a general recipe: it is what happened on my machine.

## 📋 Table of Contents

- [How it ends up](#how-it-ends-up)
- [What is behind it](#what-is-behind-it)
- [The storage](#the-storage)
- [What failed along the way](#what-failed-along-the-way)
- [Using it day to day](#using-it-day-to-day)
- [What it costs](#what-it-costs)
- [References](#references)

## How it ends up

The iPad still turns on into iPadOS 17.7.11. Next to it there is a 16 GB Linux partition with Omarchy A, a desktop on Arch Linux ARM. To boot Linux I connect the iPad to the Mac, put it in DFU mode and run `orchard launch`. Once it is up, I get in over SSH or over the serial console on the cable.

## What is behind it

An iPad does not boot like a PC: there is no menu to pick a USB stick. The iPad 6's A10 Fusion has a boot ROM flaw, **checkm8**, and Orchard uses it to get in. The chain is checkm8, then PongoOS, then m1n1 and finally the Linux kernel. It is done from the computer on every boot and it lives in the iPad's RAM, so turning it off brings iPadOS back.

![The iPad 6 showing the Linux kernel log on screen while booting in Orchard's hardware-check mode](ipad6-arranque-linux.jpg){width=50%}

*The Linux kernel booting on the iPad, with the log filling the screen (Orchard's `hardware-check` mode). I covered the MAC addresses and the SSH key in the log.*

Orchard is the installer and launcher; Omarchy A is the system that gets installed. The project documents them at [Orchard](https://orchardlinux.org/) and in its explanation of [how Omarchy A works](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md).

## The storage

Before installing you have to make room. iPadOS takes up an APFS container and the installer needs at least 10 GB free behind it for Linux. With iPadOS 17.7.10 I had about 22 GB in use and APFS could not give them up. I restored the iPad to factory state on iPadOS 17.7.11 and then it worked: I reserved 16 GB for Linux without giving up iPadOS.

![The iPad 6 showing Orchard's installer screen: Splitting the storage, warning that it can take around 30 minutes](ipad6-dividiendo-almacenamiento.jpg){width=50%}

*The iPad during the storage split. The screen warns that it can take around 30 minutes, that it may freeze or look idle, and that you must not restart it or unplug the cable.*

![Orchard's window on the Mac with the split in progress: iPadOS shrinking to 16 GB](ipad6-orchard-mac.jpg){width=70%}

*Orchard's window on the Mac at the same moment: "iPadOS is shrinking to 16 GB", with 0 of 16 GB released.*

## What failed along the way

| What happened | What I did |
|---|---|
| With iPadOS 17.7.10, APFS would not give up the 10 GB minimum | Restore to factory state on iPadOS 17.7.11 and try again |
| I tried erasing iPadOS entirely and could not install from `recovery` mode: the USB restart kept falling back into `recovery` | I dropped it and restored iPadOS again |
| In the graphical app, switching the channel from `Edge` to `Stable` cancelled the download and **Install** stuck on `Still downloading Omarchy A: 0%`, with the iPad already in install mode | Close the app without restarting the iPad and run the install from the terminal |

That last one fixed everything: from the terminal the installer picked up the iPad on the first try and finished in 2 min 29 s.

## Using it day to day

The daily routine is always the same. Booting Linux means connecting the cable, entering DFU and running `orchard launch`. To update, the desktop has an **Update** menu and from the terminal you switch channel with `omarchy-channel-set`. The first thing to do is change the temporary password with `passwd`.

## What it costs

- **Every boot needs a computer.** The boot is *tethered*: without the Mac and the cable the iPad boots iPadOS. For something you want always on, that is a serious limit.
- **16 GB less for iPadOS** on a 32 GB iPad.
- **I have not measured anything.** I do not cover performance, battery or how the desktop behaves with touch: I have not tested them in an orderly way.

## References

- [Technical guide: Orchard and Omarchy A on an iPad 6](ipad6_orchard_omarchy.md)
- [Orchard Linux](https://orchardlinux.org/)
- [OrchardLinux/tools on GitHub](https://github.com/OrchardLinux/tools)
- [How Omarchy A works](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md)
