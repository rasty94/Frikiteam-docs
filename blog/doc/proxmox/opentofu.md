---
title: "Tus VMs de Proxmox escritas en Git con OpenTofu"
description: "Cómo pasar de clonar máquinas a mano a declararlas en ficheros: un token con permisos justos, varias VMs con for_each y qué mirar en el plan antes de aplicar."
updated: 2026-12-26
---

Clonas la plantilla, cambias el nombre, ajustas CPU y memoria, pones la IP y arrancas. Son dos minutos. A la quinta máquina ya no sabes qué IP le diste a cada una, hay una con 4 GB porque «era una prueba» y, si reinstalas el nodo, toca reconstruirlo todo de memoria.

[OpenTofu](https://opentofu.org/) convierte esas máquinas en un fichero de texto que puedes guardar en Git. Escribes cuántas quieres y cómo son, él te enseña qué va a cambiar y después lo hace. Necesitas un Proxmox VE 9, OpenTofu 1.10 o posterior y una [plantilla cloud-init](cloud_init_templates.md). Aquí la plantilla es la VM 9000 del nodo `pve`.

Los comandos y el código están contrastados con la documentación, sin ejecutarse en una máquina.

## Un token que solo sirva para esto

La tentación es usar el usuario root y olvidarse. Mejor un usuario propio con un token que puedas revocar sin tocar nada más. Para hablar con Proxmox usaremos el provider [`bpg/proxmox`](https://github.com/bpg/terraform-provider-proxmox), y este rol cubre clonar, configurar, arrancar y borrar máquinas. En la consola del nodo:

```bash
pveum user add tofu@pve --comment "OpenTofu"

pveum role add TofuVM --privs "VM.Allocate VM.Clone VM.Audit VM.PowerMgmt \
VM.Config.CPU VM.Config.Memory VM.Config.Disk VM.Config.Network VM.Config.Cloudinit \
VM.Config.Options VM.Config.HWType VM.Config.CDROM VM.GuestAgent.Audit \
Datastore.AllocateSpace Datastore.Audit SDN.Use SDN.Audit Sys.Audit"

pveum user token add tofu@pve provider --privsep 1

# con privsep, hay que dar el permiso al usuario y al token
pveum acl modify / --users tofu@pve --roles TofuVM
pveum acl modify / --tokens 'tofu@pve!provider' --roles TofuVM
```

El secreto del token se muestra una sola vez, así que guárdalo en tu gestor de contraseñas. Si más adelante un `apply` devuelve un 403 nombrando un privilegio, añade ese y solo ese. Algunas operaciones, como ciertos passthrough o los `hookscript`, Proxmox las reserva a `root@pam` y ningún token puede hacerlas.

## Conectar el provider

El provider todavía está en la serie 0.x y entre versiones menores puede haber cambios que rompen. Fija la minor, y sube leyendo las [notas de versión](https://github.com/bpg/terraform-provider-proxmox/releases). La 0.127.0 es la última a 26 de diciembre de 2026.

```hcl
# versions.tf
terraform {
  required_version = ">= 1.10"

  required_providers {
    proxmox = {
      source  = "bpg/proxmox"
      version = "~> 0.127.0"
    }
  }
}

# provider.tf
provider "proxmox" {
  endpoint = "https://pve.lan:8006/"
}
```

```bash
export PROXMOX_VE_API_TOKEN='tofu@pve!provider=xxxxxxxx-xxxx-xxxx-xxxx-xxxxxxxxxxxx'
tofu init
```

El token entra por variable de entorno y nunca queda en un fichero del repositorio. Si tu nodo tiene un certificado autofirmado, añade `insecure = true`, sabiendo que dejas de verificar con quién hablas.

## Varias máquinas en un mapa

Cada máquina es una línea del mapa `vms`. El resto es la receta común:

```hcl
# vms.tf
locals {
  vms = {
    web01 = { id = 201, ip = "192.168.1.201", cores = 2, memory = 2048 }
    web02 = { id = 202, ip = "192.168.1.202", cores = 2, memory = 2048 }
    db01  = { id = 210, ip = "192.168.1.210", cores = 4, memory = 8192 }
  }
}

resource "proxmox_virtual_environment_vm" "vm" {
  for_each = local.vms

  name      = each.key
  node_name = "pve"
  vm_id     = each.value.id

  clone {
    vm_id   = 9000 # la plantilla cloud-init
    retries = 3
  }

  cpu {
    cores = each.value.cores
  }

  memory {
    dedicated = each.value.memory
  }

  network_device {
    bridge = "vmbr0"
  }

  agent {
    enabled = true # solo si la plantilla arranca qemu-guest-agent
  }

  initialization {
    ip_config {
      ipv4 {
        address = "${each.value.ip}/24"
        gateway = "192.168.1.1"
      }
    }

    user_account {
      username = "admin"
      keys     = [trimspace(file("~/.ssh/id_ed25519.pub"))]
    }
  }
}
```

Se usa `for_each` en lugar de `count` por una razón práctica. Con `count` las máquinas se identifican por su posición, y al quitar la primera de la lista OpenTofu querría recrear las siguientes. Con un mapa, borrar `web01` solo destruye `web01`.

El bloque `agent` conviene declararlo siempre. La plantilla puede tenerlo activado, y si el agente no está en marcha dentro de la VM, el provider se queda esperándolo hasta 15 minutos.

## Lee el plan antes de decir que sí

```bash
tofu plan -out=tfplan   # lee lo que va a cambiar
tofu apply tfplan       # aplica exactamente eso
```

Fíjate en el símbolo de cada recurso. `~` es un cambio sobre la máquina que ya existe; `-/+` significa destruirla y crearla otra vez, y con ella se va el disco. En las que guarden datos añade `lifecycle { prevent_destroy = true }`, que hace fallar el plan antes que proponer el borrado.

El mismo plan te delata los cambios hechos a mano. Si subes la memoria desde la web, la siguiente ejecución propondrá devolverla al valor del código. Con `tofu plan -refresh-only` ves solo lo que ha cambiado fuera y decides si lo llevas al fichero o dejas que se revierta.

## Las máquinas que ya tenías

No hace falta recrearlas. Un bloque `import` las adopta, con `nodo/vmid` como identificador, y OpenTofu puede escribirte un borrador de su configuración:

```hcl
# import.tf
import {
  to = proxmox_virtual_environment_vm.legacy
  id = "pve/105"
}
```

```bash
tofu plan -generate-config-out=legacy.tf
```

Ese borrador hay que limpiarlo y repetir `tofu plan` hasta que no proponga cambios. Si aplicas antes, modificarás la máquina real.

Queda dónde guardar el estado, el fichero que relaciona tu código con las VMs. Puede contener contraseñas, así que fuera de Git, cifrado y con bloqueo.

## Para seguir

- [La página completa](https://docs.frikiteam.es/doc/proxmox/opentofu/), con el backend S3, la importación en bloque y la tabla de errores.
- [Estado de OpenTofu y Terraform](../terraform/terraform_state.md).
