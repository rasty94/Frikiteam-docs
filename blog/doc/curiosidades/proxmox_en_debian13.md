---
title: "Instalar Proxmox VE 9 encima de un Debian 13 que ya tienes"
description: "Cuándo compensa montar Proxmox sobre Debian en lugar de usar la ISO, y los pasos en orden: nombre del equipo, kernel, paquetes y puente de red."
updated: 2026-12-26
---

Tienes un servidor con Debian 13 recién instalado, con las particiones como tú querías, y quieres que además sea un hipervisor. Se puede.

Si no tienes esa razón, usa la ISO de Proxmox. Es el camino recomendado y te ahorra todo lo que viene. Instalar encima de Debian tiene sentido cuando necesitas un particionado que el instalador no te da. El recorrido es el de la [guía oficial](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie), sin probar aquí en una máquina.

Parte de un Debian amd64 mínimo, con IP estática, sin escritorio y con acceso de administrador.

## El nombre tiene que resolver a la IP de verdad

Debian suele dejar en `/etc/hosts` una línea `127.0.1.1` con el nombre del equipo. Proxmox necesita que ese nombre apunte a una IP que no sea de loopback, y si no, los servicios del clúster fallan. Cambia la IP y el nombre por los tuyos:

```bash
sudo sed -i.bak '/^127\.0\.1\.1/d' /etc/hosts
echo "192.168.1.10  pve01.example.lan pve01" | sudo tee -a /etc/hosts
hostname --ip-address   # tiene que devolver 192.168.1.10, no 127.x
```

No sigas hasta que el último comando devuelva la dirección correcta.

## El repositorio

```bash
sudo wget https://enterprise.proxmox.com/debian/proxmox-archive-keyring-trixie.gpg -O /usr/share/keyrings/proxmox-archive-keyring.gpg
sha256sum /usr/share/keyrings/proxmox-archive-keyring.gpg
# debe coincidir con:
# 136673be77aba35dcce385b28737689ad64fd785a797e57897589aed08db6e45

sudo tee /etc/apt/sources.list.d/pve-install-repo.sources <<'EOF'
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
```

Es el repositorio sin suscripción, válido para casa o laboratorio. Si vas a usarlo en producción, la suscripción da acceso al repositorio enterprise.

## Primero el kernel

```bash
sudo apt update && sudo apt full-upgrade -y
sudo apt install -y proxmox-default-kernel
sudo reboot
```

El orden importa: algunos paquetes de Proxmox esperan características de su kernel, así que se arranca con él antes de instalar nada más.

## Después, Proxmox

```bash
sudo apt install -y proxmox-ve postfix open-iscsi chrony
sudo apt remove linux-image-amd64 'linux-image-6.12*'
sudo update-grub
sudo apt remove os-prober
```

Postfix preguntará cómo enviar correo. Si no tienes un servidor de correo propio, `Local only` basta.

El kernel de Debian se quita para que no dé guerra en futuras actualizaciones. `os-prober` se elimina porque recorre todas las particiones, incluidas las de tus máquinas virtuales, y puede ofrecerlas en el arranque; si tienes arranque dual, déjalo.

La instalación añade el repositorio enterprise. Sin suscripción, `apt update` se quejará: añade `Enabled: false` en `/etc/apt/sources.list.d/pve-enterprise.sources`.

## El puente de red

Entra en `https://pve01.example.lan:8006` como `root`, con autenticación PAM. Para que las máquinas salgan a la red hace falta un puente, `vmbr0`, que la instalación sobre Debian no crea. Proxmox lo gestiona en `/etc/network/interfaces`, y puedes crearlo desde la interfaz web o escribirlo así, con el nombre real de tu tarjeta en lugar de `eno1`:

```text
auto lo
iface lo inet loopback

auto eno1
iface eno1 inet manual

auto vmbr0
iface vmbr0 inet static
    address 192.168.1.10/24
    gateway 192.168.1.1
    bridge-ports eno1
    bridge-stp off
    bridge-fd 0
```

La IP pasa de la tarjeta al puente. Haz este cambio con acceso físico o por consola remota: un error aquí y dejas de entrar por SSH.

Con la red en marcha, define el almacenamiento en Datacenter, programa las copias y restaura una máquina de prueba antes de confiar en ellas.

## Para seguir

- [La página completa](https://docs.frikiteam.es/doc/curiosidades/proxmox_en_debian13/), con bonding, VLAN y ajustes posteriores.
- [Plantillas cloud-init](../proxmox/cloud_init_templates.md) para tus primeras máquinas.
