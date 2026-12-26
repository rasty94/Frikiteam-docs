---
title: "Checkov en tu Terraform: cazar el bucket abierto en el pull request"
description: "Primer escaneo de Terraform y Ansible con Checkov, qué hacer con la lista de fallos y cómo bloquear en CI sin que el equipo lo apague."
updated: 2026-12-26
---

Copias un recurso de un ejemplo, `terraform apply` funciona y nadie vuelve a mirarlo. Meses después resulta que aquel bucket no tenía bloqueado el acceso público. Con la infraestructura en código, el descuido se repite cada vez que alguien copia el bloque.

[Checkov](https://www.checkov.io/) lee los ficheros sin desplegar nada y señala esos descuidos. Necesita Python 3.10 o posterior:

```bash
pip install checkov
checkov -d . --compact --quiet
```

## Lo que sale la primera vez

Un bucket con solo el nombre suspende varias comprobaciones. Entre ellas, que no registra accesos (`CKV_AWS_18`), que no tiene versionado (`CKV_AWS_21`) y que le falta el bloqueo de acceso público (`CKV2_AWS_6`). Esas tres se arreglan así:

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

Seguirán saliendo avisos: cifrado con KMS, replicación entre regiones, ciclo de vida, notificaciones. Y el bucket de logs tendrá los suyos. No todos merecen la pena en todos los proyectos.

Lo que descartes, descártalo por escrito y en el propio recurso:

```hcl
resource "aws_s3_bucket" "logs" {
  # checkov:skip=CKV_AWS_144:Son logs, no necesitan réplica en otra región
  bucket = "frikiteam-data-logs"
}
```

Una excepción con motivo se puede discutir en una revisión. Apagar la regla para todo el repositorio la hace desaparecer.

## Ansible también

El mismo escáner revisa playbooks. Una descarga por `http://` con `validate_certs: false` dispara `CKV2_ANSIBLE_2` y `CKV_ANSIBLE_2`: la primera por el protocolo, la segunda por desactivar la comprobación del certificado.

## Que bloquee donde no se puede saltar

Un hook de pre-commit avisa pronto, pero `git commit --no-verify` lo esquiva. La barrera tiene que estar en CI:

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

Si lo activas así en un repositorio con años encima, el primer pull request fallará por cosas que no ha tocado y alguien pondrá `soft_fail: true` para siempre. Empieza con una lista corta usando `--check CKV2_AWS_6,CKV_AWS_18` (la acción admite la misma lista en `check`) y amplíala según limpies.

## Y TFLint

Checkov mira seguridad. [TFLint](https://github.com/terraform-linters/tflint) mira errores de Terraform y, con el plugin de tu proveedor, cosas como un tipo de instancia que no existe. Lo añadiría después, cuando Checkov ya no dé ruido. Si ya usas Trivy, `trivy config` cubre buena parte de lo mismo que Checkov y no hace falta tener los dos.

El flujo de CI y el `skip` no están probados en un repositorio real: antes de fiarte, sube un fallo a propósito y comprueba que el pull request se pone en rojo.

## Para seguir

La [guía completa en la documentación](https://docs.frikiteam.es/doc/cybersecurity/seguridad_iac/) tiene la configuración de TFLint, pre-commit y el informe SARIF. Para escanear imágenes y dependencias, [escaneo de vulnerabilidades](escaneo_vulnerabilidades.md).
