---
title: "Move your Terraform state to S3 without it wanting to create everything again"
description: "From a file on your laptop to a shared, locked bucket: the order of the steps, the flag you must not confuse and how to know it went well."
updated: 2026-12-26
---

The `terraform.tfstate` lives on your laptop. It works, until a colleague has to apply a change and you send them the file over chat, or until the laptop decides not to switch on.

That file is Terraform's only memory. It records that `aws_instance.web` is that particular machine in your account. Without it, Terraform does not think something is wrong: it thinks nothing exists and proposes creating it. It also holds passwords and keys in plain text, even if you marked them as `sensitive`.

Let us move it to S3. It is only a few steps, but the order matters.

## Before anything else

Check that the state is not in Git, and never will be:

```text
*.tfstate
*.tfstate.*
.terraform/
```

And make a copy. With the local state:

```bash
terraform state pull > copia-antes.tfstate
```

That copy holds the same secrets as the original. Treat it the same way and delete it once everything is verified.

## The bucket, separately

The bucket cannot be managed from the same state it is going to hold. Create it once, in a separate configuration:

```hcl
resource "aws_s3_bucket" "tfstate" {
  bucket = "acme-tfstate-prod"
}

resource "aws_s3_bucket_versioning" "tfstate" {
  bucket = aws_s3_bucket.tfstate.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "tfstate" {
  bucket                  = aws_s3_bucket.tfstate.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}
```

Versioning is your undo. The day someone clobbers the state, you recover the previous version of the object.

## Changing the backend

In your usual project:

```hcl
terraform {
  required_version = ">= 1.11"

  backend "s3" {
    bucket       = "acme-tfstate-prod"
    key          = "plataforma/red/terraform.tfstate"
    region       = "eu-west-1"
    encrypt      = true
    use_lockfile = true
  }
}
```

This block does not accept variables, so the values are written literally. `key` is the path inside the bucket: a different one per component and per environment.

`use_lockfile` stops two people applying at once, and it is off by default. If you have seen guides with a DynamoDB table, that method is [marked as deprecated](https://developer.hashicorp.com/terraform/language/backend/s3) since Terraform 1.11.

And now the step that matters:

```bash
terraform init -migrate-state
terraform state list
terraform plan
```

`-migrate-state` copies the state to the bucket. Its cousin `-reconfigure` does the opposite: it ignores the one you had and starts clean. If you pick the wrong flag, the next `plan` will want to create all your infrastructure from scratch.

So there is only one proof that it went well: `plan` says there are no changes. If it proposes creating or destroying anything, stop. Do not apply. The original file is still on your disk and you have the copy.

From here on, your colleagues do not need you to send them anything: they pull the repository, run `terraform init` with their own AWS credentials and read the same state you do. Once you have seen it work, delete the copy and any local `.tfstate` files left behind.

## When a lock shows up

One day the network will drop halfway through an `apply` and the next one will fail with `Error acquiring the state lock`. The message says who holds it and since when. Look at it before doing anything and ask around. `terraform force-unlock <ID>` only removes the lock; if the other operation is still alive, you end up with two writes at once, which is exactly what you wanted to avoid.

With OpenTofu it is the same, swapping `terraform` for `tofu`, though adjust `required_version` to yours (`use_lockfile` exists since 1.10).

This migration has not been tested against a real account.

## Where to go next

The natural next step is having the pipeline apply without stored keys, with [GitHub Actions](../cicd/github_actions.md) and OIDC. The minimal IAM policy, `import`, `state mv` and detecting manual changes are on the [state page of the documentation](https://docs.frikiteam.es/en/doc/terraform/terraform_state/).
