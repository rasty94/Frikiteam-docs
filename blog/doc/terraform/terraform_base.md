---
title: "Terraform desde cero sin cuenta en la nube: plan, apply y el fichero que no debes perder"
description: "Un primer ejemplo que crea un fichero en tu equipo para entender el ciclo y el estado antes de tocar infraestructura que cuesta dinero."
updated: 2026-12-26
---

Has creado un servidor, una red y tres reglas de firewall pinchando en una consola web. Funciona. Ahora te piden otro entorno igual y no sabes qué marcaste en cada pantalla.

Con Terraform eso se escribe en ficheros: describes lo que quieres que exista y la herramienta calcula qué hay que crear, cambiar o borrar. Conviene leer ese cálculo antes de aceptarlo: yo me he llevado algún susto por una configuración mal preparada. Para entender cómo piensa no hace falta ninguna nube. Vamos a gestionar un fichero en tu propio equipo.

## Terraform u OpenTofu

Desde 2023 hay dos. HashiCorp pasó Terraform a la [licencia BSL](https://github.com/hashicorp/terraform/blob/main/LICENSE), que permite usarlo en producción pero no venderlo como producto que compita con los suyos, y de ahí salió [OpenTofu](https://opentofu.org/), con licencia libre MPL 2.0 y bajo la Linux Foundation.

Comparten lenguaje y comandos, pero cada uno va sumando funciones propias, así que no los trates como intercambiables para siempre. Si empiezas de cero y nada te ata, yo cogería OpenTofu. Si en el trabajo ya se usa Terraform, quédate con Terraform. Todo lo que sigue vale para los dos cambiando `tofu` por `terraform`.

## Describir lo que quieres

En un directorio vacío, crea `main.tf`:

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

El **provider** es el complemento que sabe hablar con algo: aquí, con tu disco; en otro proyecto, con AWS o con Proxmox. El **resource** es lo que quieres que exista. La variable permite reutilizarlo y el output te devuelve un dato al terminar.

## Plan antes de apply

```bash
tofu init
tofu plan
tofu apply
```

`init` descarga el provider. `plan` no toca nada: enseña lo que haría, y aquí debe decir que va a añadir un recurso. `apply` lo vuelve a mostrar, pide confirmación y lo hace.

Ahora lanza `tofu plan` otra vez. Dirá que no hay cambios. Ese es el sentido de todo esto: no repites acciones, comparas lo descrito con lo que hay.

Prueba a cambiar la variable:

```bash
tofu plan -var entorno=otro
```

Verás que el fichero no se modifica, sino que se **reemplaza**: destruir y crear. En un fichero da igual. En una base de datos, no. Lee el plan entero siempre y busca las líneas que hablan de reemplazar o destruir antes de escribir `yes`.

El ejemplo está probado con OpenTofu 1.13.13.

## El estado

Después del `apply` aparece `terraform.tfstate`. Es la memoria de la herramienta: relaciona cada bloque de tu código con la cosa real que creó. Si lo pierdes, los recursos siguen existiendo pero Terraform ya no sabe que son suyos.

Dos normas desde el primer día. Ese fichero [puede contener secretos en texto plano](https://developer.hashicorp.com/terraform/language/manage-sensitive-data), así que no lo subas a Git. Y en cuanto seáis dos personas, o una con dos equipos, muévelo a un almacenamiento remoto con bloqueo y versionado. En S3, por ejemplo, el bloqueo se activa con [`use_lockfile`](https://developer.hashicorp.com/terraform/language/backend/s3); la tabla de DynamoDB que verás en tutoriales antiguos está obsoleta en Terraform.

Para recoger este experimento, `tofu destroy`.

## Cuando pases a la nube

El ciclo es el mismo, con dos diferencias: las credenciales van fuera del código y cada recurso puede costar dinero. No empieces importando toda tu infraestructura. Coge algo pequeño y nuevo, haz que el `plan` salga limpio y crece desde ahí. Los módulos tienen sentido cuando te ves copiando el mismo bloque por segunda vez.

## Para seguir

La [página de Terraform y OpenTofu en la documentación](https://docs.frikiteam.es/doc/terraform/terraform_base/) reúne conceptos, comandos y ejemplos de AWS. Si ya usas Terraform y quieres cambiar, sigue la [guía de migración de OpenTofu](https://opentofu.org/docs/intro/migration/), con copia del estado por delante.
