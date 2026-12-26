---
title: "Mueve el state de Terraform a S3 sin que quiera crearlo todo otra vez"
description: "Del fichero en tu portátil a un bucket compartido y con bloqueo: el orden de los pasos, el flag que no debes confundir y cómo saber que ha salido bien."
updated: 2026-12-26
---

El `terraform.tfstate` vive en tu portátil. Funciona, hasta que un compañero tiene que aplicar un cambio y le mandas el fichero por chat, o hasta que el portátil decide no encender.

Ese fichero es la única memoria de Terraform. Ahí está apuntado que `aws_instance.web` es esa máquina concreta de tu cuenta. Sin él, Terraform no piensa que algo va mal: piensa que no existe nada y propone crearlo. Además guarda contraseñas y claves en claro, aunque las hayas marcado como `sensitive`.

Vamos a llevarlo a S3. Son pocos pasos, pero el orden importa.

## Antes de nada

Comprueba que el state no está en Git, ni lo va a estar:

```text
*.tfstate
*.tfstate.*
.terraform/
```

Y haz una copia. Con el state local:

```bash
terraform state pull > copia-antes.tfstate
```

Esa copia tiene los mismos secretos que el original. Trátala igual y bórrala cuando todo esté verificado.

## El bucket, aparte

El bucket no puede gestionarse desde el mismo state que va a guardar. Créalo una vez, en una configuración separada:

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

El versionado es tu deshacer. El día que alguien pise el state, recuperas la versión anterior del objeto.

## Cambiar el backend

En tu proyecto de siempre:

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

Este bloque no admite variables, así que los valores van escritos tal cual. El `key` es la ruta dentro del bucket: uno distinto por componente y por entorno.

`use_lockfile` impide que dos personas apliquen a la vez, y viene desactivado. Si has visto guías con una tabla de DynamoDB, ese método está [marcado como obsoleto](https://developer.hashicorp.com/terraform/language/backend/s3) desde Terraform 1.11.

Y ahora el paso que importa:

```bash
terraform init -migrate-state
terraform state list
terraform plan
```

`-migrate-state` copia el state al bucket. Su primo `-reconfigure` hace lo contrario: ignora el que tenías y empieza en limpio. Si te equivocas de flag, el siguiente `plan` querrá crear toda tu infraestructura desde cero.

Por eso la prueba de que ha salido bien es una sola: `plan` dice que no hay cambios. Si propone crear o destruir algo, para. No apliques. El fichero original sigue en tu disco y tienes la copia.

A partir de aquí, tus compañeros no necesitan que les mandes nada: se bajan el repositorio, ejecutan `terraform init` con sus propias credenciales de AWS y leen el mismo state que tú. Cuando hayas visto que funciona, borra la copia y los `.tfstate` locales que hayan quedado.

## Cuando aparezca un bloqueo

Un día se cortará la red a mitad de un `apply` y el siguiente fallará con `Error acquiring the state lock`. El mensaje dice quién lo tiene y desde cuándo. Míralo antes de hacer nada y pregunta. `terraform force-unlock <ID>` solo borra el candado; si la otra operación sigue viva, acabas con dos escrituras a la vez, que es justo lo que querías evitar.

Con OpenTofu es lo mismo cambiando `terraform` por `tofu`, aunque ajusta `required_version` a la tuya (`use_lockfile` existe desde la 1.10).

La migración no está probada contra una cuenta real.

## Para seguir

El siguiente paso natural es que el pipeline aplique sin claves guardadas, con [GitHub Actions](../cicd/github_actions.md) y OIDC. La política IAM mínima, `import`, `state mv` y la detección de cambios hechos a mano están en la [página del state de la documentación](https://docs.frikiteam.es/doc/terraform/terraform_state/).
