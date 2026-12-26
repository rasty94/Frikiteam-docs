---
title: "Your Proxmox VMs written down in Git with OpenTofu"
description: "How to go from cloning machines by hand to declaring them in files: a token with just enough permissions, several VMs with for_each and what to check in the plan before applying."
updated: 2026-12-26
---

You clone the template, change the name, adjust CPU and memory, set the IP and boot. Two minutes. By the fifth machine you no longer know which IP you gave each one, one of them has 4 GB because "it was a test", and if you reinstall the node you have to rebuild everything from memory.

[OpenTofu](https://opentofu.org/) turns those machines into a text file you can keep in Git. You write how many you want and what they look like, it shows you what is going to change and then does it. You need Proxmox VE 9, OpenTofu 1.10 or later and a [cloud-init template](cloud_init_templates.md). Here the template is VM 9000 on the `pve` node.

The commands and code are checked against the documentation and have not been run on a machine.

## A token that only does this

It is tempting to use the root user and forget about it. A dedicated user is better, with a token you can revoke without touching anything else. To talk to Proxmox we will use the [`bpg/proxmox`](https://github.com/bpg/terraform-provider-proxmox) provider, and this role covers cloning, configuring, starting and deleting machines. In the node shell:

```bash
pveum user add tofu@pve --comment "OpenTofu"

pveum role add TofuVM --privs "VM.Allocate VM.Clone VM.Audit VM.PowerMgmt \
VM.Config.CPU VM.Config.Memory VM.Config.Disk VM.Config.Network VM.Config.Cloudinit \
VM.Config.Options VM.Config.HWType VM.Config.CDROM VM.GuestAgent.Audit \
Datastore.AllocateSpace Datastore.Audit SDN.Use SDN.Audit Sys.Audit"

pveum user token add tofu@pve provider --privsep 1

# with privsep, grant the permission to both the user and the token
pveum acl modify / --users tofu@pve --roles TofuVM
pveum acl modify / --tokens 'tofu@pve!provider' --roles TofuVM
```

The token secret is shown only once, so keep it in your password manager. If an `apply` later returns a 403 naming a privilege, add that one and only that one. Some operations, such as certain passthroughs or `hookscript`, are reserved by Proxmox for `root@pam` and no token can do them.

## Wire up the provider

The provider is still in the 0.x series and minor versions may include breaking changes. Pin the minor and read the [release notes](https://github.com/bpg/terraform-provider-proxmox/releases) before moving up. 0.127.0 is the latest as of 26 December 2026.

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

The token comes in through an environment variable and never ends up in a file in the repository. If your node has a self-signed certificate, add `insecure = true`, knowing that you stop verifying who you are talking to.

## Several machines in one map

Each machine is one line of the `vms` map. The rest is the shared recipe:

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
    vm_id   = 9000 # the cloud-init template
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
    enabled = true # only if the template runs qemu-guest-agent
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

`for_each` is used instead of `count` for a practical reason. With `count`, machines are identified by position, so removing the first one from the list would make OpenTofu want to recreate the following ones. With a map, deleting `web01` only destroys `web01`.

Always declare the `agent` block. The template may have it enabled, and if the agent is not running inside the VM, the provider waits for it for up to 15 minutes.

## Read the plan before saying yes

```bash
tofu plan -out=tfplan   # read what is going to change
tofu apply tfplan       # applies exactly that
```

Look at the symbol next to each resource. `~` is a change to the machine that already exists; `-/+` means destroying it and creating it again, and the disk goes with it. For those holding data add `lifecycle { prevent_destroy = true }`, which makes the plan fail instead of proposing the deletion.

The same plan exposes changes made by hand. If you raise the memory from the web UI, the next run will propose putting it back to the value in the code. With `tofu plan -refresh-only` you see only what changed outside and decide whether to copy it into the file or let it be reverted.

## The machines you already had

You do not need to recreate them. An `import` block adopts them, with `node/vmid` as the identifier, and OpenTofu can write you a draft of their configuration:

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

Clean up that draft and repeat `tofu plan` until it proposes no changes. If you apply before that, you will modify the real machine.

That leaves where to keep the state, the file that maps your code to the VMs. It can contain passwords, so keep it out of Git, encrypted and locked.

## Where to go next

- [The full page](https://docs.frikiteam.es/en/doc/proxmox/opentofu/), with the S3 backend, bulk import and the error table.
- [OpenTofu and Terraform state](../terraform/terraform_state.md).
