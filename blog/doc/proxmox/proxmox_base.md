---
title: "Proxmox VE recién instalado: tu primera VM, un contenedor y un backup que puedas restaurar"
description: "Los primeros pasos en Proxmox VE 9 con los comandos justos: repositorio de actualizaciones, máquina virtual, contenedor LXC y copia de seguridad"
updated: 2026-12-26
---

Has instalado Proxmox VE en ese equipo que tenías libre, abres `https://IP-DEL-SERVIDOR:8006`, entras como `root` y te encuentras un árbol a la izquierda, un montón de pestañas y ninguna máquina. ¿Por dónde empiezas?

Yo seguiría este orden: actualizaciones, una máquina virtual, un contenedor y un backup restaurado. Con eso ya sabes si el equipo te sirve, y todo lo demás puede esperar. Los comandos son para la serie 9, que [a fecha de hoy va por la 9.3](https://pve.proxmox.com/wiki/Roadmap) sobre Debian 13.

## Antes de crear nada: el repositorio

Proxmox VE trae activado el repositorio `enterprise`, que [pide una suscripción](https://pve.proxmox.com/pve-docs/pve-admin-guide.html). Si no la tienes, las actualizaciones fallarán. En el nodo, entra en Updates, Repositories, desactiva el enterprise y añade el `No-Subscription`. Proxmox avisa de que ese repositorio está menos probado y no lo recomienda para producción, así que en una empresa paga la suscripción. En un laboratorio de casa es lo habitual.

Después, actualiza desde la misma pantalla y reinicia si ha entrado un kernel nuevo.

## VM o contenedor

Una máquina virtual arranca su propio kernel. Un contenedor LXC comparte el del host, gasta menos y arranca antes, a cambio de estar menos aislado y de que solo puede ser Linux. Para un servicio pequeño y tuyo, un contenedor. Si necesitas otro sistema operativo, módulos de kernel propios o vas a ejecutar algo en lo que no confías, una VM.

## La primera VM

Sube una ISO desde la interfaz (almacenamiento `local`, ISO Images) y crea la máquina. El asistente de «Create VM» está bien para la primera vez. Desde la terminal queda así:

```bash
qm create 100 --name ubuntu --memory 2048 --cores 2 \
  --scsihw virtio-scsi-single --net0 virtio,bridge=vmbr0
qm set 100 --scsi0 local-lvm:32
qm set 100 --ide2 local:iso/<tu-imagen.iso>,media=cdrom
qm set 100 --boot order='scsi0;ide2'
qm start 100
```

El `100` es el identificador, único en todo el clúster. `vmbr0` es el bridge que crea el instalador: las máquinas conectadas a él salen a tu red como un equipo más. El instalador del sistema invitado lo sigues desde la pestaña Console.

## El primer contenedor

Los contenedores no se instalan desde ISO, parten de una plantilla. Primero se actualiza el catálogo y se descarga:

```bash
pveam update
pveam available --section system
pveam download local <plantilla>
```

Copia el nombre exacto que salga en la lista y crea el contenedor:

```bash
pct create 200 local:vztmpl/<plantilla> \
  --hostname web --memory 512 --cores 1 \
  --rootfs local-lvm:8 \
  --net0 name=eth0,bridge=vmbr0,ip=dhcp \
  --ssh-public-keys /root/mi-clave.pub \
  --unprivileged 1
pct start 200
pct enter 200
```

Deja `--unprivileged 1`, que es el valor por defecto al crear: el `root` de dentro no es `root` en el host.

## El backup, antes de confiar en nada

Los snapshots vienen muy bien antes de tocar algo (`qm snapshot 100 antes-de-actualizar`), pero viven en el mismo disco que la máquina. Si muere el disco, mueren los dos. Una copia de verdad va a otro sitio: un NAS por NFS, otro disco o un [Proxmox Backup Server](../backups/pbs.md).

Los trabajos programados se crean en Datacenter, Backup, donde eliges máquinas, destino, horario y cuántas copias guardar. Para hacer una a mano se usa `vzdump`, igual para VM y contenedor:

```bash
vzdump 100 --storage local --mode snapshot --compress zstd
```

Y ahora restáurala, que es la parte que casi siempre se deja para luego. Usa un identificador libre para no pisar la original:

```bash
qmrestore /var/lib/vz/dump/vzdump-qemu-100-<fecha>.vma.zst 110
```

Para un contenedor el comando es `pct restore` y los argumentos van al revés, primero el identificador y luego el fichero. Antes de arrancar la copia, desconecta su red o apaga la original: las dos tienen la misma configuración dentro.

## Lo que dejaría para después

El clúster y la alta disponibilidad piden [al menos tres nodos, o dos con un QDevice](https://pve.proxmox.com/pve-docs/pve-admin-guide.html) que aporte el tercer voto. Ceph pide todavía más hardware. Con un solo equipo no necesitas ninguno de los dos.

El cortafuegos sí merece un rato pronto, pero con cuidado: antes de activarlo a nivel de datacenter, comprueba que tu red de gestión sigue llegando a los puertos 8006 y 22.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

- [La guía completa: instalación, redes, Ceph, certificados y herramientas](https://docs.frikiteam.es/doc/proxmox/proxmox_base/)
- [Actualizar de Proxmox VE 8 a 9](../curiosidades/upgrade_pve8_a_pve9.md)
