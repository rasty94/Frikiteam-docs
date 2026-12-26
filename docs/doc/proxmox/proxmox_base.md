---
title: "Proxmox VE Complete Guide: Enterprise Virtualization Platform"
tags: ['proxmox', 'virtualization', 'containers', 'backups']
description: "Comprehensive guide to Proxmox Virtual Environment. Learn KVM virtualization, LXC containers, clustering, storage, networking, backup, and management tools for enterprise-grade virtualization."
keywords: Proxmox VE, virtualization, KVM, QEMU, LXC containers, clustering, high availability, backup, storage, networking, enterprise, open source, Debian, virtual machines, containers
updated: 2026-12-26
difficulty: beginner
estimated_time: 28 min
category: Virtualización
status: published
last_reviewed: 2026-12-26
prerequisites: ["Ninguno"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Proxmox VE

Guía completa de Proxmox Virtual Environment: plataforma de virtualización empresarial de código abierto.

## 📋 Tabla de Contenidos

- [Introducción](#introduccion)
- [Instalación](#instalacion)
- [Configuración Básica](#configuracion-basica)
- [Gestión de Máquinas Virtuales](#gestion-de-maquinas-virtuales)
- [Contenedores LXC](#contenedores-lxc)
- [Almacenamiento](#almacenamiento)
- [Redes](#redes)
- [Backup y Recuperación](#backup-y-recuperacion)
- [Clustering](#clustering)
- [Seguridad](#seguridad)
- [Monitoreo](#monitoreo)
- [Casos de Uso](#casos-de-uso)
- [Herramientas Útiles](#herramientas-utiles)
- [Referencias](#referencias)

## Introducción

Proxmox Virtual Environment (Proxmox VE) es una plataforma de virtualización empresarial de código abierto que combina:

- **Virtualización de máquinas virtuales** (KVM/QEMU)
- **Contenedores LXC** para aplicaciones ligeras
- **Gestión web unificada** con interfaz intuitiva
- **Almacenamiento distribuido** con múltiples opciones
- **Clustering** para alta disponibilidad
- **Backup integrado** con múltiples destinos

### Características Principales

- **Código abierto**: Basado en Debian GNU/Linux
- **Alto rendimiento**: KVM para virtualización de hardware
- **Escalabilidad**: Clustering nativo para múltiples nodos
- **Flexibilidad**: Soporte para múltiples tipos de almacenamiento
- **Seguridad**: Contenedores LXC aislados
- **Monitoreo**: Métricas en tiempo real

## Instalación

### Requisitos del Sistema

- **CPU**: 64-bit con soporte para virtualización (Intel VT-x/AMD-V)
- **RAM**: Mínimo 4GB, recomendado 8GB+
- **Almacenamiento**: Mínimo 32GB, recomendado 100GB+
- **Red**: Interfaz de red configurada

### Instalación desde ISO

1. **Descargar ISO** desde https://www.proxmox.com/en/downloads
2. **Crear USB booteable** o usar PXE
3. **Bootear** desde el medio de instalación
4. **Seguir el asistente** de instalación

```bash
# Instalación desatendida: el fichero de respuestas es un TOML (answer.toml)
# que se incrusta en la ISO con proxmox-auto-install-assistant
proxmox-auto-install-assistant prepare-iso /ruta/proxmox-ve.iso \
  --fetch-from iso --answer-file /ruta/answer.toml
```

El formato del fichero está en [Automated Installation](https://pve.proxmox.com/wiki/Automated_Installation).

### Instalación sobre Debian

```bash
# Proxmox VE 9 sobre Debian 13 (Trixie). Sigue antes la guía oficial:
# hostname y /etc/hosts van primero.
cat > /etc/apt/sources.list.d/pve-install-repo.sources << EOF
Types: deb
URIs: http://download.proxmox.com/debian/pve
Suites: trixie
Components: pve-no-subscription
Signed-By: /usr/share/keyrings/proxmox-archive-keyring.gpg
EOF
wget https://enterprise.proxmox.com/debian/proxmox-archive-keyring-trixie.gpg \
  -O /usr/share/keyrings/proxmox-archive-keyring.gpg

apt update && apt full-upgrade
apt install proxmox-default-kernel
systemctl reboot
# Tras reiniciar
apt install proxmox-ve postfix open-iscsi chrony
```

Guía oficial: [Install Proxmox VE on Debian 13 Trixie](https://pve.proxmox.com/wiki/Install_Proxmox_VE_on_Debian_13_Trixie).

## Configuración Básica

### Acceso a la Interfaz Web

```bash
# URL de acceso
https://IP-DEL-SERVIDOR:8006

# Credenciales por defecto
Usuario: root
Contraseña: (la configurada durante la instalación)
```

### Configuración de Red

```bash
# Editar configuración de red
nano /etc/network/interfaces

# Ejemplo de configuración
auto lo
iface lo inet loopback

auto vmbr0
iface vmbr0 inet static
    address 192.168.1.100/24
    gateway 192.168.1.1
    bridge-ports eth0
    bridge-stp off
    bridge-fd 0
```

### Configuración de DNS

```bash
# Editar resolv.conf
nano /etc/resolv.conf

# Añadir servidores DNS
nameserver 8.8.8.8
nameserver 8.8.4.4
```

## Gestión de Máquinas Virtuales

### Crear una VM desde la Interfaz Web

1. **Navegar** a Datacenter → Nodo → Create VM
2. **Configurar** parámetros básicos:

   - **General**: Nombre, ID, OS Type
   - **OS**: ISO image, OS version
   - **System**: SCSI controller, Qemu agent
   - **Hard Disk**: Size, storage location
   - **CPU**: Sockets, cores
   - **Memory**: RAM allocation
   - **Network**: Bridge, model

### Crear VM desde Línea de Comandos

```bash
# Crear VM con ID 100
qm create 100 --name "Ubuntu-Server" --memory 2048 --cores 2

# Añadir disco
qm set 100 --scsi0 local-lvm:32

# Añadir ISO
qm set 100 --ide2 local:iso/ubuntu-22.04-server-amd64.iso,media=cdrom

# Configurar boot
qm set 100 --boot order='scsi0;ide2'

# Configurar red
qm set 100 --net0 virtio,bridge=vmbr0

# Iniciar VM
qm start 100
```

### Gestión Avanzada de VMs

```bash
# Clonar VM
qm clone 100 101 --name "Ubuntu-Server-Clone"

# Migrar VM
qm migrate 100 target-node --online

# Snapshot
qm snapshot 100 snap1

# Backup
vzdump 100 --storage local --mode snapshot

# Monitoreo
qm monitor 100
```

## Contenedores LXC

### Crear Contenedor

```bash
# Crear contenedor Ubuntu
pct create 200 local:vztmpl/ubuntu-22.04-standard_22.04-1_amd64.tar.zst \
  --hostname ubuntu-ct \
  --memory 512 \
  --cores 1 \
  --rootfs local-lvm:8 \
  --net0 name=eth0,bridge=vmbr0,ip=192.168.1.200/24,gw=192.168.1.1

# Iniciar contenedor
pct start 200

# Acceder al contenedor
pct enter 200
```

### Gestión de Contenedores

```bash
# Listar contenedores
pct list

# Parar contenedor
pct stop 200

# Reiniciar contenedor
pct reboot 200

# Clonar contenedor
pct clone 200 201

# Backup
vzdump 200 --storage local --mode snapshot
```

## Almacenamiento

### Tipos de Almacenamiento

- **local**: Almacenamiento local en el nodo
- **local-lvm**: LVM para VMs y contenedores
- **NFS**: Sistema de archivos de red
- **Ceph**: Almacenamiento distribuido
- **iSCSI**: Bloque de red
- **ZFS**: Sistema de archivos avanzado

### Configurar NFS

```bash
# Añadir almacenamiento NFS
pvesm add nfs nfs-storage --server 192.168.1.10 --export /mnt/storage --content images,iso,vztmpl
```

### Configurar Ceph

```bash
# En cada nodo: instalar los paquetes de Ceph
pveceph install

# En un nodo: configuración inicial, con red dedicada
pveceph init --network 10.10.10.0/24

# En al menos tres nodos: un monitor y los OSD (borra lo que haya en el disco)
pveceph mon create
pveceph osd create /dev/sdb

# Una vez: crear el pool y añadirlo como almacenamiento
pveceph pool create vmpool --add_storages
```

## Redes

### Configuración de Bridge

```bash
# Bridge simple
auto vmbr0
iface vmbr0 inet static
    address 192.168.1.100/24
    gateway 192.168.1.1
    bridge-ports eth0
    bridge-stp off
    bridge-fd 0
```

### VLAN

```bash
# Bridge con VLAN
auto vmbr0.100
iface vmbr0.100 inet static
    address 192.168.100.100/24
    vlan-raw-device vmbr0
```

### Bonding

```bash
# Bond de dos interfaces
auto bond0
iface bond0 inet manual
    bond-slaves eth0 eth1
    bond-mode 802.3ad
    bond-miimon 100

auto vmbr0
iface vmbr0 inet static
    address 192.168.1.100/24
    gateway 192.168.1.1
    bridge-ports bond0
    bridge-stp off
    bridge-fd 0
```

## Backup y Recuperación

### Configurar Backup

```bash
# Los trabajos programados se crean en Datacenter -> Backup
# y quedan guardados en /etc/pve/jobs.cfg
cat /etc/pve/jobs.cfg
```

### Backup Manual

```bash
# Backup de una VM o de un contenedor (mismo comando)
vzdump 100 --storage local --mode snapshot --compress zstd
vzdump 200 --storage local --mode snapshot --compress zstd

# Restaurar: ojo al orden de los argumentos. Usa un ID libre para probar
qmrestore /var/lib/vz/dump/vzdump-qemu-100-<fecha>.vma.zst 110
pct restore 210 /var/lib/vz/dump/vzdump-lxc-200-<fecha>.tar.zst
```

## Clustering

### Crear Cluster

```bash
# En el primer nodo
pvecm create cluster1

# En nodos adicionales
pvecm add 192.168.1.100
```

### Gestión del Cluster

```bash
# Ver estado del cluster
pvecm status

# Migrar VM entre nodos
qm migrate 100 nodo2 --online

# Configurar HA (High Availability)
ha-manager add vm:100
ha-manager add ct:200
```

## Seguridad

### Configuración de Firewall

```bash
# El firewall se configura en la GUI o en ficheros de /etc/pve/firewall/
# /etc/pve/firewall/cluster.fw
#   [OPTIONS]
#   enable: 1
# Antes de activarlo, asegura que tu red de gestión llega a los puertos 8006 y 22

# Activar el filtrado en la interfaz de una VM (las reglas van en 100.fw)
qm set 100 --net0 virtio,bridge=vmbr0,firewall=1
```

### Certificados SSL

```bash
# Let's Encrypt con el cliente ACME integrado (puerto 80 accesible desde Internet)
pvenode acme account register default admin@tudominio.com
pvenode config set --acme domains=proxmox.tudominio.com
pvenode acme cert order
```

## Monitoreo

### Métricas del Sistema

```bash
# Ver uso de recursos
pvesm status
qm list
pct list

# Monitoreo de red
iftop -i vmbr0
```

### Logs

```bash
# Servicios de Proxmox
journalctl -u pvedaemon -u pveproxy -f

# Tareas (backups, migraciones...)
ls /var/log/pve/tasks/
```

## Casos de Uso

### Entorno de Desarrollo

```bash
# Crear VM de desarrollo
qm create 300 --name "Dev-Ubuntu" --memory 4096 --cores 4
qm set 300 --scsi0 local-lvm:50
qm set 300 --net0 virtio,bridge=vmbr0
qm set 300 --ide2 local:iso/ubuntu-22.04-desktop-amd64.iso,media=cdrom
```

### Servidor Web

```bash
# Crear contenedor para web
pct create 400 local:vztmpl/ubuntu-22.04-standard_22.04-1_amd64.tar.zst \
  --hostname webserver \
  --memory 1024 \
  --cores 2 \
  --rootfs local-lvm:20 \
  --net0 name=eth0,bridge=vmbr0,ip=192.168.1.10/24,gw=192.168.1.1
```

### Base de Datos

```bash
# VM para base de datos
qm create 500 --name "DB-Server" --memory 8192 --cores 4
qm set 500 --scsi0 local-lvm:100
qm set 500 --scsi1 local-lvm:200  # Disco adicional para datos
qm set 500 --net0 virtio,bridge=vmbr0
```

## Buenas Prácticas

- ✅ **Usar snapshots** antes de cambios importantes
- ✅ **Configurar backups automáticos** regulares
- ✅ **Monitorear recursos** del sistema
- ✅ **Usar contenedores LXC** para aplicaciones ligeras
- ✅ **Configurar HA** para servicios críticos
- ✅ **Mantener actualizado** el sistema
- ✅ **Documentar configuraciones** importantes
- ✅ **Usar VLANs** para separar redes

## Herramientas Útiles

### ProxMenux

[ProxMenux](https://github.com/MacRimi/ProxMenux) es un menú interactivo de terminal, de la comunidad, para tareas habituales en Proxmox VE. Su README trae la instalación; revisa el script antes de ejecutarlo como root.

### PVETUI

PVETUI (Proxmox Virtual Environment Terminal User Interface) es una herramienta de interfaz de usuario basada en terminal escrita en Go que permite gestionar Proxmox VE completamente desde el terminal, inspirada en herramientas como k9s y lazydocker.

**Características principales:**

- Rendimiento rápido y navegación fluida entre nodos, VMs y contenedores
- Gestión completa de máquinas virtuales, contenedores LXC y clusters Proxmox
- Soporte para múltiples perfiles de conexión
- Autenticación segura con tokens API o contraseñas, con renovación automática
- Shells SSH integrados y acceso VNC embebido
- Soporte para plugins (incluyendo instalador de scripts comunitarios)
- Navegación por teclado estilo Vim (h, j, k, l, etc.)
- Temas personalizables y multiplataforma (Linux, macOS, Windows)

**Instalación:**

```bash
# Opción 1: Usando Go (Linux/macOS)
go install github.com/devnullvoid/pvetui/cmd/pvetui@latest

# Opción 2: Binarios precompilados
# Descargar desde https://github.com/devnullvoid/pvetui/releases

# Opción 3: Usando gestores de paquetes
# Arch Linux: yay -S pvetui-bin
# macOS: brew install --cask devnullvoid/pvetui/pvetui
# Windows: scoop bucket add pvetui https://github.com/devnullvoid/scoop-pvetui; scoop install pvetui

# Opción 4: Docker
git clone https://github.com/devnullvoid/pvetui.git
cd pvetui
cp .env.example .env
docker compose run --rm pvetui
```

**Uso básico:**

- Ejecutar `pvetui` para iniciar la interfaz
- En el primer lanzamiento, configurar perfil de conexión
- Navegar con Alt+1 (Nodos), Alt+2 (Guests), Alt+3 (Tareas)
- Usar 'm' para menús de acciones, 's' para SSH, 'v' para VNC

## Vídeos

### Videos tutoriales

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; max-width: 100%; height: auto;">
  <iframe src="https://www.youtube.com/embed/7qRAqUzgQXI" frameborder="0" allowfullscreen style="position: absolute; top: 0; left: 0; width: 100%; height: 100%;"></iframe>
</div>

*Video: Proxmox VE desde cero - Instalación y configuración completa*

- **Documentación oficial**: https://pve.proxmox.com/pve-docs/
- **Wiki de Proxmox**: https://pve.proxmox.com/wiki/Main_Page
- **Foro de la comunidad**: https://forum.proxmox.com/
- **Repositorio Git**: https://git.proxmox.com/
- **Descargas**: https://www.proxmox.com/en/downloads
- **PVETUI**: https://github.com/devnullvoid/pvetui

---

!!! tip "¿Buscas comandos rápidos?"
    Consulta nuestras **[Recetas rápidas](../recipes.md#proxmox)** para comandos copy-paste comunes.

!!! warning "¿Problemas con Proxmox?"
    Revisa nuestra **[sección de troubleshooting](../../troubleshooting.md)** para soluciones a errores comunes.

## Referencias

- [proxmox.com](https://www.proxmox.com/en/downloads)
- [Official documentation](https://pve.proxmox.com/pve-docs/)
- [Proxmox Wiki](https://pve.proxmox.com/wiki/Main_Page)
- [Community forum](https://forum.proxmox.com/)
- [Git repository](https://git.proxmox.com/)
- [PVETUI](https://github.com/devnullvoid/pvetui)
- [Actualizar Proxmox VE 8 a Proxmox VE 9 (Debian 13 Trixie)](../curiosidades/upgrade_pve8_a_pve9.md)
