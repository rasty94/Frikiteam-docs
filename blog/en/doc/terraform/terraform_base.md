---
title: "Terraform from scratch without a cloud account: plan, apply and the file you must not lose"
description: "A first example that creates a file on your own computer, to understand the cycle and the state before touching infrastructure that costs money."
updated: 2026-12-26
---

You have created a server, a network and three firewall rules by clicking around a web console. It works. Now you are asked for another identical environment and you do not know what you ticked on each screen.

With Terraform that gets written in files: you describe what you want to exist and the tool works out what to create, change or delete. Read that before accepting it: I have had the odd scare from a badly prepared configuration. You do not need any cloud to understand how it thinks. We are going to manage a file on your own computer.

## Terraform or OpenTofu

Since 2023 there are two. HashiCorp moved Terraform to the [BSL license](https://github.com/hashicorp/terraform/blob/main/LICENSE), which lets you use it in production but not sell it as a product competing with theirs, and out of that came [OpenTofu](https://opentofu.org/), under the free MPL 2.0 license and the Linux Foundation.

They share language and commands, but each keeps adding features of its own, so do not treat them as interchangeable forever. If you are starting from zero and nothing ties you down, I would take OpenTofu. If work already uses Terraform, stay with Terraform. Everything below applies to both, swapping `tofu` for `terraform`.

## Describing what you want

In an empty directory, create `main.tf`:

```hcl
terraform {
  required_providers {
    local = {
      source  = "hashicorp/local"
      version = "~> 2.9"
    }
  }
}

variable "entorno" {
  type    = string
  default = "pruebas"
}

resource "local_file" "saludo" {
  filename = "${path.module}/saludo.txt"
  content  = "Entorno: ${var.entorno}\n"
}

output "ruta" {
  value = local_file.saludo.filename
}
```

The **provider** is the plugin that knows how to talk to something: here, your disk; in another project, AWS or Proxmox. The **resource** is what you want to exist. The variable lets you reuse it and the output hands you a value at the end.

## Plan before apply

```bash
tofu init
tofu plan
tofu apply
```

`init` downloads the provider. `plan` touches nothing: it shows what it would do, and here it should say it will add one resource. `apply` shows it again, asks for confirmation and does it.

Now run `tofu plan` again. It will say there are no changes. That is the point of all this: you do not repeat actions, you compare what is described with what exists.

Try changing the variable:

```bash
tofu plan -var entorno=otro
```

You will see that the file is not modified but **replaced**: destroy and create. For a file it does not matter. For a database it does. Always read the whole plan and look for the lines that mention replacing or destroying before typing `yes`.

The example has been tested with OpenTofu 1.13.13.

## The state

After the `apply`, `terraform.tfstate` appears. It is the tool's memory: it links each block of your code to the real thing it created. If you lose it, the resources still exist but Terraform no longer knows they are its own.

Two rules from day one. That file [can contain secrets in plain text](https://developer.hashicorp.com/terraform/language/manage-sensitive-data), so do not commit it to Git. And as soon as you are two people, or one with two computers, move it to remote storage with locking and versioning. On S3, for example, locking is enabled with [`use_lockfile`](https://developer.hashicorp.com/terraform/language/backend/s3); the DynamoDB table you will see in old tutorials is deprecated in Terraform.

To clean up this experiment, `tofu destroy`.

## When you move to the cloud

The cycle is the same, with two differences: credentials live outside the code and each resource can cost money. Do not start by importing your whole infrastructure. Take something small and new, get the `plan` to come out clean and grow from there. Modules make sense when you catch yourself copying the same block for the second time.

## Where to go next

The [Terraform and OpenTofu page in the documentation](https://docs.frikiteam.es/en/doc/terraform/terraform_base/) collects concepts, commands and AWS examples. If you already use Terraform and want to switch, follow the [OpenTofu migration guide](https://opentofu.org/docs/intro/migration/), with a copy of the state first.
