---
title: "Someone got into your server: what to collect before you reboot it"
description: "Isolate without powering off, dump the memory, record what is running and copy the disk: the order that keeps you from erasing the answers about how they got in."
updated: 2026-12-26
---

The server is behaving oddly: a process you don't know is eating the CPU and there are connections to an address that means nothing to you. The first impulse is to reboot. If you do, you lose the memory, the connections and the processes, and with them a good part of what would tell you how they got in.

Before fixing anything you have to collect, and order matters: what disappears first goes first.

## Isolate it, but leave it on

If it is a Proxmox virtual machine, disconnect its network card from the hypervisor:

```bash
qm config 100 | grep ^net
qm set 100 --net0 virtio=BC:24:11:AA:BB:CC,bridge=vmbr0,link_down=1
```

The second line is an example. Copy yours exactly as the first one prints it and add only `link_down=1`, because if you change the MAC you are altering evidence. On a physical server, shut the port on the switch.

## Memory first

RAM holds things that exist nowhere else: processes whose executable has already been deleted, keys in clear text and commands that never reached the history. [AVML](https://github.com/microsoft/avml), from Microsoft, dumps it with a single binary and no modules to compile. Run it from a USB stick and store the result off the affected disk too:

```bash
sudo ./avml acquire /mnt/usb/memoria.lime
sha256sum /mnt/usb/memoria.lime | tee /mnt/usb/memoria.sha256
```

With kernel lockdown enabled, AVML cannot read memory, so check your servers on a quiet day. And write down the output of `uname -r`: analysing the dump with [Volatility 3](https://volatility3.readthedocs.io/) requires the symbols of that exact kernel.

## Then, what is running

Connections, processes, deleted files still open and loaded modules. All of it to an external disk:

```bash
OUT=/mnt/usb/triaje; mkdir -p "$OUT"
ss -tupan  > "$OUT/conexiones.txt"
ps auxf    > "$OUT/procesos.txt"
lsof -nP +L1 > "$OUT/borrados-abiertos.txt"
lsmod      > "$OUT/modulos.txt"
last -F    > "$OUT/accesos.txt"
sha256sum "$OUT"/*.txt > "$OUT/MANIFIESTO.sha256"
```

Don't fully trust what you read. An attacker with root may have replaced `ps` or `ss`, so bring your own binaries if you have them ready. Not even that is enough against a malicious kernel module, which is why it pays to compare with the memory dump later.

If you see a process whose executable shows up as `(deleted)`, copy it from `/proc/<pid>/exe` before it exits. It is among the most valuable things you will find.

## And after that, the disk

On Proxmox there is no need to touch the guest. A snapshot-mode backup runs with the machine up:

```bash
vzdump 100 --mode snapshot --storage forense --compress zstd
```

Here `forense` is the name of a storage you must have created. To analyse, restore that copy as a new machine and leave it without network before booting it. You never work on the original.

## Write it down as you go

One line per action: what you collected, from where, at what time in UTC and with which command. Hash every file the moment you create it. It feels like paperwork at three in the morning, but if this ends up with the insurer or in a police report, it is what lets you show nobody touched anything.

Do all that work on a machine with no access to production, and don't run anything that comes out of the copies.

## What you need beforehand

The best evidence is usually the one that is no longer on the machine. Whoever has root can rewrite local logs. Those shipped to another server before the intrusion, they cannot. If you don't have a central collector and synchronised clocks today, start there; [Wazuh: logs and rules](../monitoring/wazuh_logs.md) shows one way to set it up.

The other thing is the USB stick: AVML downloaded, your trusted binaries and a full rehearsal on a throwaway machine. Nobody compiles anything at three in the morning.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Where to go next

Chain of custody, the timeline, YARA and the Volatility plugins are on the [full documentation page](https://docs.frikiteam.es/en/doc/cybersecurity/forense_digital/). How to run the rest of the incident, who decides what and when to contain, is in [Incident response](respuesta_incidentes.md).
