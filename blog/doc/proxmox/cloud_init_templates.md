---
title: "Una plantilla en Proxmox y dejas de instalar Debian a mano"
description: "Prepara una vez una plantilla de Debian 13 con cloud-init y saca máquinas nuevas con un clon, una IP y un arranque."
updated: 2026-12-26
---

Necesitas una máquina para probar algo. Subes la ISO, contestas al instalador, esperas, reinicias y entras por consola a poner la IP y tu clave SSH. Veinte minutos después tienes una VM igual que las cinco anteriores, salvo en lo que se te ha olvidado esta vez.

Debian publica [imágenes cloud](https://cloud.debian.org/images/cloud/): discos ya instalados que en el primer arranque leen de fuera quién eres, qué red tienen y qué hacer. Eso lo hace cloud-init, y Proxmox sabe [generar los datos que espera](https://pve.proxmox.com/wiki/Cloud-Init_Support). Preparas la imagen una vez, la conviertes en plantilla y cada máquina nueva es un clon.

Pasos contrastados con la documentación; sin probar de principio a fin en una máquina.

## La imagen y la VM base

En el nodo Proxmox, descarga la variante `genericcloud`, pensada para máquinas virtuales, y comprueba la suma:

```bash
cd /var/tmp
wget https://cloud.debian.org/images/cloud/trixie/latest/debian-13-genericcloud-amd64.qcow2
wget https://cloud.debian.org/images/cloud/trixie/latest/SHA512SUMS
sha512sum --ignore-missing -c SHA512SUMS
```

Con ella creas una VM. El 9000 es una costumbre para plantillas; cambia `local-lvm` y `vmbr0` si tu almacenamiento o tu bridge se llaman de otra forma.

```bash
qm create 9000 --name debian13-cloud --ostype l26 \
  --memory 2048 --cores 2 \
  --net0 virtio,bridge=vmbr0 --scsihw virtio-scsi-pci

qm set 9000 --scsi0 local-lvm:0,import-from=/var/tmp/debian-13-genericcloud-amd64.qcow2
qm set 9000 --ide2 local-lvm:cloudinit   # la unidad con los datos de cloud-init
qm set 9000 --boot order=scsi0
qm set 9000 --serial0 socket --vga serial0
qm set 9000 --agent enabled=1
```

La consola serie está ahí porque muchas imágenes cloud la necesitan. Si la pantalla se queda en negro, prueba a volver a la VGA normal.

## Usuario, clave y red

```bash
qm set 9000 --ciuser admin
qm set 9000 --sshkeys ~/.ssh/id_ed25519.pub
qm set 9000 --ipconfig0 ip=dhcp
```

`--sshkeys` recibe la ruta de un fichero con claves públicas, una por línea. Existe `--cipassword`, pero quédate con las claves: la contraseña acaba guardada, cifrada, en los datos de cloud-init.

## Un detalle antes de cerrar la plantilla

La imagen no trae `qemu-guest-agent`, el paquete que permite a Proxmox ver las IP de la VM, apagarla limpiamente y dejar el sistema de ficheros consistente en las copias. Puedes pedir que se instale en cada clon con un fragmento de cloud-init.

Se entrega como `vendor=`, que **se suma** a lo que genera Proxmox. Con `user=` lo sustituirías entero y tu usuario y tu clave dejarían de aplicarse.

```bash
grep -A4 '^dir: local' /etc/pve/storage.cfg
pvesm set local --content iso,vztmpl,backup,snippets   # añade snippets a los tipos que ya tuviera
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

No arranques la 9000 antes de convertirla. Si lo haces, cloud-init ya se habrá ejecutado y los clones pueden compartir identidad; dentro de la VM se arregla con `cloud-init clean --logs --machine-id` antes de apagarla.

En un clúster, el fragmento tiene que estar en un almacenamiento accesible desde todos los nodos donde pueda acabar la máquina.

## Sacar una máquina nueva

```bash
qm clone 9000 123 --name web01
qm disk resize 123 scsi0 +18G          # antes del primer arranque
qm set 123 --ipconfig0 ip=192.168.1.123/24,gw=192.168.1.1
qm set 123 --nameserver 192.168.1.1
qm start 123
```

La imagen trae un disco de 3 GB, por eso se amplía antes de arrancar y cloud-init estira la partición solo.

Ese clon es enlazado: sale casi al instante, ocupa muy poco y depende de la plantilla, que no podrás borrar mientras exista. Para algo que va a vivir años añade `--full 1` y tendrás una copia independiente. Yo dejaría los enlazados para laboratorio y usaría completos para todo lo que te daría pena perder.

Si la VM no coge lo que le pediste, `qm cloudinit dump 123 user` enseña en el nodo lo que se le está entregando, y `cloud-init status --long` dentro de ella cuenta qué ha hecho con ello.

Cambiar el usuario después del primer arranque no sirve de mucho, porque buena parte de cloud-init se ejecuta una sola vez.

## Para seguir

- [La página completa](https://docs.frikiteam.es/doc/proxmox/cloud_init_templates/), con clones, snippets y errores frecuentes.
- [Declarar las máquinas con OpenTofu](opentofu.md), usando esta plantilla como origen.
