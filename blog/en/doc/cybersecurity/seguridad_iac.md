---
title: "Checkov on your Terraform: catch the open bucket in the pull request"
description: "A first scan of Terraform and Ansible with Checkov, what to do with the list of failures and how to block in CI without the team switching it off."
updated: 2026-12-26
---

You copy a resource from an example, `terraform apply` works and nobody looks at it again. Months later it turns out that bucket never had public access blocked. With infrastructure as code, the slip repeats every time someone copies the block.

[Checkov](https://www.checkov.io/) reads the files without deploying anything and points out those slips. It needs Python 3.10 or later:

```bash
pip install checkov
checkov -d . --compact --quiet
```

## What comes up the first time

A bucket with nothing but a name fails several checks. Among them: it does not log access (`CKV_AWS_18`), it has no versioning (`CKV_AWS_21`) and it lacks the public access block (`CKV2_AWS_6`). Those three are fixed like this:

```hcl
resource "aws_s3_bucket" "data" {
  bucket = "frikiteam-data"
}

resource "aws_s3_bucket" "logs" {
  bucket = "frikiteam-data-logs"
}

resource "aws_s3_bucket_versioning" "data" {
  bucket = aws_s3_bucket.data.id
  versioning_configuration {
    status = "Enabled"
  }
}

resource "aws_s3_bucket_public_access_block" "data" {
  bucket                  = aws_s3_bucket.data.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_s3_bucket_logging" "data" {
  bucket        = aws_s3_bucket.data.id
  target_bucket = aws_s3_bucket.logs.id
  target_prefix = "log/"
}
```

Warnings will remain: KMS encryption, cross-region replication, lifecycle, notifications. And the logs bucket will have its own. Not all of them are worth it in every project.

Whatever you dismiss, dismiss it in writing and on the resource itself:

```hcl
resource "aws_s3_bucket" "logs" {
  # checkov:skip=CKV_AWS_144:These are logs, no need for a replica in another region
  bucket = "frikiteam-data-logs"
}
```

An exception with a reason can be argued in a review. Turning the rule off for the whole repository makes it vanish.

## Ansible too

The same scanner checks playbooks. A download over `http://` with `validate_certs: false` triggers `CKV2_ANSIBLE_2` and `CKV_ANSIBLE_2`: the first for the protocol, the second for disabling certificate verification.

## Block where it cannot be skipped

A pre-commit hook warns early, but `git commit --no-verify` gets around it. The barrier has to be in CI:

```yaml
name: IaC
on: pull_request

jobs:
  checkov:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: bridgecrewio/checkov-action@v12
        with:
          directory: .
          framework: terraform,ansible
          soft_fail: false
```

If you enable it like this on a repository with years behind it, the first pull request will fail over things it did not touch and someone will set `soft_fail: true` forever. Start with a short list using `--check CKV2_AWS_6,CKV_AWS_18` (the action accepts the same list in `check`) and grow it as you clean up.

## And TFLint

Checkov looks at security. [TFLint](https://github.com/terraform-linters/tflint) looks at Terraform errors and, with your provider's plugin, things such as an instance type that does not exist. I would add it later, once Checkov stops being noisy. If you already use Trivy, `trivy config` covers much of the same ground as Checkov and you do not need both.

The CI workflow and the `skip` have not been tried on a real repository: before you trust them, push a failure on purpose and check that the pull request turns red.

## Where to go next

The [full guide in the documentation](https://docs.frikiteam.es/en/doc/cybersecurity/seguridad_iac/) has the TFLint configuration, pre-commit and the SARIF report. To scan images and dependencies, [vulnerability scanning](escaneo_vulnerabilidades.md).
