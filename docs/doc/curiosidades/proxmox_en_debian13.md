---
title: "Instalar Proxmox VE 9 sobre Debian 13 (Trixie)"
description: "Instalación paso a paso de Proxmox VE 9 sobre Debian 13 (Trixie): repositorios, kernel, puente de red y verificaciones."
tags: ['documentation', 'proxmox', 'virtualization', 'linux']
updated: 2026-12-26
difficulty: advanced
estimated_time: 13 min
category: General
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conocimientos básicos de DevOps"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Instalar Proxmox VE 9 sobre Debian 13 (Trixie)

> Esta guía describe cómo instalar Proxmox VE 9.x sobre una instalación mínima de Debian 13 (Trixie). Está orientada a entornos caseros y de laboratorio. Para producción, sigue la documentación oficial de Proxmox.

## Requisitos previos

- **Sistema base**: Debian 13 minimal (amd64) con red y acceso sudo
- **Nombre de host** configurado (FQDN recomendado)
- **Actualizaciones aplicadas** y reinicio si el kernel lo requiere
- **Acceso root** o usuario con sudo

## 1) Preparar el sistema

Actualiza el sistema y paquetes esenciales:

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y curl gnupg lsb-release ca-certificates apt-transport-https
```

Configura el hostname y `/etc/hosts` (ajusta `pve01` y el dominio):

```bash
echo "pve01.example.lan" | sudo tee /etc/hostname
sudo hostnamectl set-hostname pve01.example.lan
# Quita la línea 127.0.1.1 que deja Debian: el hostname debe resolver a la IP real
sudo sed -i.bak '/^127\.0\.1\.1/d' /etc/hosts
cat <<'EOF' | sudo tee -a /etc/hosts
# Proxmox
192.168.1.10  pve01.example.lan pve01
EOF
hostname --ip-address   # debe devolver la IP real
```

Si quieres, deshabilita `swap` (opcional, la guía oficial no lo pide):

```bash
sudo swapoff -a
sudo sed -i.bak '/\sswap\s/s/^/#/' /etc/fstab
```

Configura la zona horaria y NTP:

```bash
sudo timedatectl set-timezone Europe/Madrid
sudo apt install -y chrony   # la guía oficial desaconseja systemd-timesyncd en servidores
```

## 2) Repositorios Proxmox

Añade el repositorio `pve-no-subscription` (adecuado para lab) para Proxmox 9 en Debian 13 (trixie):

```bash
sudo wget https://enterprise.proxmox.com/debian/proxmox-archive-keyring-trixie.gpg -O /usr/share/keyrings/proxmox-archive-keyring.gpg
sha256sum /usr/share/keyrings/proxmox-archive-keyring.gpg
# 136673be77aba35dcce385b28737689ad64fd785a797e57897589aed08db6e45

sudo tee /etc/apt/sources.list.d/pve-install-repo.sources <<'EOF'
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

## 3) Instalar Proxmox VE

Primero el kernel de Proxmox y un reinicio; después los paquetes ([guía oficial](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie)):

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y proxmox-default-kernel
sudo reboot
```

```bash
sudo apt install -y proxmox-ve postfix open-iscsi chrony
sudo apt remove linux-image-amd64 'linux-image-6.12*'
sudo update-grub
sudo apt remove os-prober
sudo reboot
```

- Selecciona `No configuration` en Postfix si no enviarás correo desde el host.
- Quitar el kernel de Debian evita problemas en futuras actualizaciones. `os-prober` puede añadir al arranque particiones de las VMs; consérvalo solo si tienes arranque dual.

## 4) Primer acceso Web UI

Accede vía navegador a:

- https://pve01.example.lan:8006
- Usuario: `root`
- Autenticación: `PAM` (por defecto)

Aparecerá un aviso de suscripción: sin clave, es lo esperado.

## 5) Ajustes recomendados

- Actualiza el sistema desde `Shell` o la UI.
- Configura `Datacenter → Storage` según tus discos (LVM-Thin, ZFS, NFS, CIFS).
- Habilita `open-iscsi` al arranque:

```bash
sudo systemctl enable --now iscsid
```

- Si usas ZFS, ajusta ARC si la RAM es limitada:

```bash
echo "options zfs zfs_arc_max=$((4*1024*1024*1024))" | sudo tee /etc/modprobe.d/zfs.conf
sudo update-initramfs -u
```

### Red y puente `vmbr0` (ifupdown: /etc/network/interfaces)

Proxmox gestiona la red con `ifupdown2` y `/etc/network/interfaces`, que es lo que lee la interfaz web. No definas `vmbr0` con `systemd-networkd`. Estos ejemplos sirven de partida:

- Asegúrate de tener incluida la línea para directorio de `interfaces.d` (opcional):

```bash
sudo mkdir -p /etc/network/interfaces.d
printf "source /etc/network/interfaces.d/*\n" | sudo tee -a /etc/network/interfaces >/dev/null
```

- Ejemplo 1: interfaz física en modo manual + puente `vmbr0` con IP estática:

```text
auto lo
iface lo inet loopback

# Interfaz física sin IP; la IP va en el bridge
auto eno1
iface eno1 inet manual

# Bridge principal para VMs/CTs
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports eno1
    bridge-stp off
    bridge-fd 0
```

- Ejemplo 2: bonding 802.3ad (LACP) sobre dos NICs y bridge encima:

```text
# Bond LACP
auto bond0
iface bond0 inet manual
    bond-slaves eno1 eno2
    bond-miimon 100
    bond-mode 802.3ad
    bond-xmit-hash-policy layer3+4
    lacp-rate 1

# Bridge con IP sobre el bond
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports bond0
    bridge-stp off
    bridge-fd 0
```

- Opcional: bridge consciente de VLANs (gestión sin IP o con IP en una VLAN):

```text
# Bridge VLAN-aware (sin IP)
auto vmbr0
iface vmbr0 inet manual
    bridge-ports bond0
    bridge-stp off
    bridge-fd 0
    bridge-vlan-aware yes

# Interfaz VLAN para la gestión (ej. VLAN 10)
auto vmbr0.10
iface vmbr0.10 inet static
    address 192.168.10.10/24
    gateway 192.168.10.1
```

- Recarga de red y utilidades:

```bash
sudo ifreload -a || sudo systemctl restart networking
ip -br a
bridge link
```

- Consejos de resolución de problemas:

- Verifica nombres de interfaz (ej. `ip -br a`), pueden variar (`ens18`, `enp3s0`, etc.)
- Comprueba que no haya dos puertas de enlace simultáneas o DHCP activo en la misma red
- Si usas LACP, configura el puerto del switch como LAG/802.3ad y que todos los miembros del bond coincidan
- Evita conflictos con NetworkManager: deshabilítalo si gestiona las mismas NICs (`systemctl disable --now NetworkManager`)

## 6) Limpieza del repositorio enterprise (opcional)

Para evitar avisos de repos Enterprise sin suscripción:

```bash
sudo sed -i.bak '/^Types:/a Enabled: false' /etc/apt/sources.list.d/pve-enterprise.sources
sudo apt update
```

## 7) Backup y snapshots

- Configura `Datacenter → Backup` con almacenamiento local o remoto
- Prueba un `backup` manual y la restauración de una VM de prueba
- Habilita `Guest Agent` en VMs para mejores integraciones

## 8) CLI útil

```bash
# Estado de clúster y servicios
pveversion -v
systemctl status pvedaemon pve-cluster pveproxy

# Discos y ZFS
lsblk
zpool status

# Redes
ip -br a
bridge link

```

## Referencias

- [Documentación oficial](https://pve.proxmox.com/wiki/Main_Page)
- [Repos Proxmox](https://pve.proxmox.com/wiki/Package_Repositories)
- [Guía Proxmox 9 en Debian](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie)
- [Actualizar Proxmox VE 8 a Proxmox VE 9 (Debian 13 Trixie)](upgrade_pve8_a_pve9.md)
