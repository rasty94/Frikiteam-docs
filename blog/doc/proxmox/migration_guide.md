---
title: "Antes de migrar una VM a Proxmox: lo que se comprueba con el origen encendido"
description: "Drivers virtio, tipo de CPU, contenedores LXC y vuelta atrás: lo que decide si la máquina arranca al otro lado."
updated: 2026-12-26
---

Copias el disco, creas la VM en Proxmox, le das a arrancar y Windows responde con una pantalla azul `INACCESSIBLE_BOOT_DEVICE`. El origen ya está apagado y la ventana de mantenimiento corre.

Una migración parece una copia de ficheros y en realidad es un cambio de hardware. Casi todo lo que puede salir mal se ve antes, con la máquina original todavía dando servicio.

## Que encuentre su disco

Windows no trae los drivers virtio, que son los dispositivos que Proxmox ofrece para que disco y red rindan bien. Instálalos en la VM original, antes de apagarla, con el instalador `virtio-win-guest-tools` de la [ISO de drivers](https://pve.proxmox.com/wiki/Windows_VirtIO_Drivers). Windows se queda con ellos aunque todavía no haya hardware virtio.

Si ya la apagaste, hay salida. Arranca en Proxmox con el disco de sistema en SATA y añade un segundo disco pequeño en SCSI para que Windows cargue el driver. Después apagas, mueves el disco de sistema a `scsi0` y listo.

```bash
qm set 140 --sata0 local-lvm:vm-140-disk-0 --boot order=sata0
qm set 140 --scsihw virtio-scsi-single --scsi1 local-lvm:1
```

En Linux el riesgo es el initramfs: si no lleva los módulos virtio, no encuentra la raíz. Regenéralo antes de migrar.

```bash
# Debian/Ubuntu
update-initramfs -u -k all
# RHEL/Rocky/Alma
dracut --regenerate-all --force
```

Mira también dos cosas que no dan la cara hasta el primer arranque. Si `/etc/fstab` monta por `/dev/sda1`, pásalo a UUID. Y la interfaz de red puede cambiar de nombre (de `ens192` a `ens18`, por ejemplo), con lo que la IP estática se queda sin dueño. Ten a mano la consola de Proxmox.

## El viaje desde VMware

Proxmox trae un [importador de ESXi](https://pve.proxmox.com/wiki/Migrate_to_Proxmox_VE) en la propia interfaz, que se añade como un almacenamiento más. Es por donde empezaría. No importa discos cifrados y con snapshots va bastante más lento, así que consolida y descifra antes.

A mano también se puede. Copia el descriptor del VMDK junto con su `-flat.vmdk`, crea la VM sin disco e impórtalo:

```bash
mkdir -p /var/lib/vz/import
scp 'usuario@esxi:/vmfs/volumes/datastore1/vm/vm*.vmdk' /var/lib/vz/import/
qm create 120 --name app-migrada --memory 8192 --cores 4 \
  --net0 virtio,bridge=vmbr0 --scsihw virtio-scsi-single --ostype l26
qm disk import 120 /var/lib/vz/import/vm.vmdk local-lvm
qm set 120 --scsi0 local-lvm:vm-120-disk-0 --boot order=scsi0
```

Ese ejemplo es para Linux. Si vienes de Hyper-V y la máquina es de Generación 2, arranca por UEFI: hay que crearla con `--bios ovmf` y un disco EFI, o verás una pantalla negra sin más explicación.

## Entre nodos del mismo cluster

Aquí es más fácil, con dos trampas. La primera es la CPU. Una VM con `cpu: host` ve la CPU física tal cual, y si el nodo de destino no ofrece las mismas instrucciones, la migración en caliente puede acabar con la VM caída. En un cluster con máquinas distintas, fija un [modelo común](https://pve.proxmox.com/pve-docs/qm.1.html):

```bash
qm config 100 | grep -E '^cpu'
qm set 100 --cpu x86-64-v2-AES
```

El cambio exige apagar y volver a encender la VM, así que hazlo un día tranquilo y no el día que necesitas vaciar el nodo.

La segunda trampa son los contenedores. Un LXC en marcha no se mueve en caliente: Proxmox lo apaga, lo copia y lo arranca en el destino. Cuenta con ese corte.

```bash
qm migrate 100 pve2 --online    # VM, sigue dando servicio
pct migrate 200 pve2 --restart  # contenedor, se reinicia
```

Si los discos son locales, añade `--with-local-disks` a la VM y calcula el tiempo antes: 500 GB por una red de 1 GbE son más de una hora en el mejor caso. Con ZFS puedes [replicar](https://pve.proxmox.com/pve-docs/chapter-pvesr.html) con antelación y el día del cambio solo viaja la diferencia. Y si puedes, separa el tráfico de migración de la red de corosync, porque una copia grande por ahí puede costarte el quórum.

Comprueba `pvecm status` antes de empezar. Sin quórum, `/etc/pve` queda en solo lectura y no se migra nada.

## La vuelta atrás

Es una sola regla: no destruyas el origen. Haz un backup antes, apaga limpio y deja la máquina antigua intacta durante días. Los fallos suelen aparecer con la tarea nocturna, con el backup o el lunes. Quítale el arranque automático, porque dos máquinas encendidas con la misma IP son peor que una migración fallida.

Si el servicio cambia de IP, baja el TTL del DNS unos días antes. Y decide por adelantado a qué hora, si no funciona, vuelves atrás. Sin esa hora escrita siempre se intenta «un poco más».

Lo mejor que puedes hacer con una tarde libre es importar una copia y arrancarla en una red aislada. Los drivers que faltan salen ahí, sin nadie esperando. Cuando llegue el cambio real, comprueba dentro del invitado servicios, hora y montajes, y fuera, que el backup y la monitorización apuntan a la máquina nueva.

Un aviso: los ejemplos están contrastados con la documentación, pero no probados de principio a fin en una máquina.

## Para seguir

La [página de migración en la documentación](https://docs.frikiteam.es/doc/proxmox/migration_guide/) tiene los requisitos en detalle y una tabla de síntomas y arreglos. Si todavía estás montando Proxmox, empieza por [Proxmox VE](proxmox_base.md).
