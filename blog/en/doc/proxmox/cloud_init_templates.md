---
title: "One Proxmox template and you stop installing Debian by hand"
description: "Prepare a Debian 13 cloud-init template once and get new machines with a clone, an IP and a boot."
updated: 2026-12-26
---

You need a machine to try something. You upload the ISO, answer the installer, wait, reboot and log in on the console to set the IP and your SSH key. Twenty minutes later you have a VM identical to the previous five, except for whatever you forgot this time.

Debian publishes [cloud images](https://cloud.debian.org/images/cloud/): preinstalled disks that on first boot read from outside who you are, what network they have and what to do. cloud-init does that, and Proxmox knows how to [generate the data it expects](https://pve.proxmox.com/wiki/Cloud-Init_Support). You prepare the image once, turn it into a template and every new machine is a clone.

Steps checked against the documentation; not tested end to end on a machine.

## The image and the base VM

On the Proxmox node, download the `genericcloud` variant, meant for virtual machines, and verify the checksum:

```bash
cd /var/tmp
wget https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2
wget https://cloud.debian.org/images/cloud/trixie/latest/SHA512SUMS
sha512sum --ignore-missing -c SHA512SUMS
```

With it you create a VM. 9000 is a habit for templates; change `local-lvm` and `vmbr0` if your storage or bridge have other names.

```bash
qm create 9000 --name debian13-cloud --ostype l26 \
  --memory 2048 --cores 2 \
  --net0 virtio,bridge=vmbr0 --scsihw virtio-scsi-pci

qm set 9000 --scsi0 local-lvm:0,import-from=/var/tmp/debian-13-genericcloud-amd64.qcow2
qm set 9000 --ide2 local-lvm:cloudinit   # the drive holding the cloud-init data
qm set 9000 --boot order=scsi0
qm set 9000 --serial0 socket --vga serial0
qm set 9000 --agent enabled=1
```

The serial console is there because many cloud images need it. If the screen stays black, try going back to the normal VGA.

## User, key and network

```bash
qm set 9000 --ciuser admin
qm set 9000 --sshkeys ~/.ssh/id_ed25519.pub
qm set 9000 --ipconfig0 ip=dhcp
```

`--sshkeys` takes the path to a file with public keys, one per line. `--cipassword` exists, but stick to keys: the password ends up stored, encrypted, in the cloud-init data.

## One thing before closing the template

The image does not ship `qemu-guest-agent`, the package that lets Proxmox see the VM's IPs, shut it down cleanly and keep the filesystem consistent in backups. You can ask for it to be installed in every clone with a cloud-init snippet.

It is passed as `vendor=`, which **adds to** what Proxmox generates. With `user=` you would replace it entirely and your user and key would stop applying.

```bash
grep -A4 '^dir: local' /etc/pve/storage.cfg
pvesm set local --content iso,vztmpl,backup,snippets   # adds snippets to the types it already had
mkdir -p /var/lib/vz/snippets

cat > /var/lib/vz/snippets/vendor-qga.yaml <<'EOF'
#cloud-config
packages:
  - qemu-guest-agent
runcmd:
  - systemctl start qemu-guest-agent
EOF

qm set 9000 --cicustom "vendor=local:snippets/vendor-qga.yaml"
qm template 9000
```

Do not boot 9000 before converting it. If you do, cloud-init will already have run and the clones may share an identity; inside the VM, fix it with `cloud-init clean --logs --machine-id` before shutting it down.

In a cluster, the snippet has to live on storage reachable from every node where the machine might end up.

## Get a new machine

```bash
qm clone 9000 123 --name web01
qm disk resize 123 scsi0 +18G          # before the first boot
qm set 123 --ipconfig0 ip=192.168.1.123/24,gw=192.168.1.1
qm set 123 --nameserver 192.168.1.1
qm start 123
```

The image comes with a 3 GB disk, which is why it is enlarged before booting and cloud-init stretches the partition by itself.

That clone is linked: it appears almost instantly, takes very little space and depends on the template, which you cannot delete while it exists. For something that will live for years add `--full 1` and you get an independent copy. I would keep linked clones for the lab and use full ones for anything you would hate to lose.

If the VM does not pick up what you asked for, `qm cloudinit dump 123 user` shows on the node what it is being handed, and `cloud-init status --long` inside it tells what it did with it.

Changing the user after the first boot does not achieve much, because a good part of cloud-init runs only once.

## Where to go next

- [The full page](https://docs.frikiteam.es/en/doc/proxmox/cloud_init_templates/), with clones, snippets and common errors.
- [Declare the machines with OpenTofu](opentofu.md), using this template as the source.
