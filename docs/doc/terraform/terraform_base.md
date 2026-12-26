---
title: "Terraform & OpenTofu - Infraestructura como Código"
description: "Infraestructura como código con Terraform y OpenTofu: providers, estado remoto, módulos, plan/apply y flujo en equipo."
tags: ['terraform', 'automation']
updated: 2026-12-26
difficulty: beginner
estimated_time: 9 min
category: DevOps
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conceptos de cloud"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Terraform & OpenTofu - Infraestructura como Código

## 🚀 Iniciar con Terraform en 15 minutos

¿Nuevo en Terraform? Comienza aquí:

- **[Tutorial: Primeros pasos con Terraform](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/infrastructure-as-code)** - Crea tu primera infraestructura en AWS
- **[Guía de instalación rápida](https://developer.hashicorp.com/terraform/install)** - Instala Terraform en tu sistema
- **[Tutorial interactivo](https://learn.hashicorp.com/terraform)** - Aprende con ejemplos prácticos

## Introducción a Terraform

Terraform es una herramienta de Infraestructura como Código (IaC) desarrollada por HashiCorp que permite definir y gestionar infraestructura de manera declarativa usando archivos de configuración.

## Introducción a OpenTofu

OpenTofu es un fork de Terraform que surgió en 2023 como respuesta al cambio de licencia de HashiCorp de MPL 2.0 a BSL 1.1. OpenTofu sigue bajo la licencia MPL 2.0 y busca mantener la compatibilidad con las configuraciones de Terraform, aunque cada proyecto añade ya funciones propias.

## Comparativa: Terraform vs OpenTofu

### Compatibilidad
- **Terraform**: Versión original de HashiCorp
- **OpenTofu**: comparte HCL, el flujo `init`/`plan`/`apply` y la mayoría de providers y módulos, pero la compatibilidad no es total

### Licencias
- **Terraform**: BSL 1.1 (Business Source License): permite el uso en producción, salvo ofrecerlo a terceros en un producto que compita con los de pago de HashiCorp/IBM
- **OpenTofu**: MPL 2.0 (Mozilla Public License) - verdadero código abierto

### Desarrollo
- **Terraform**: Desarrollado por HashiCorp
- **OpenTofu**: Desarrollado por la comunidad, bajo la Linux Foundation

### Roadmap
- **Terraform**: Controlado por HashiCorp
- **OpenTofu**: Roadmap abierto y dirigido por la comunidad

### Migración
Antes de migrar, haz copia del estado y del código, sigue la [guía oficial para tu versión](https://opentofu.org/docs/intro/migration/) y comprueba que `tofu plan` no propone cambios antes de aplicar nada.

## Conceptos fundamentales

### Providers
Los providers son plugins que permiten a Terraform interactuar con diferentes servicios y plataformas.

```hcl
# Configuración de provider AWS
provider "aws" {
  region = "us-west-2"
}
```

### Resources
Los resources representan objetos de infraestructura que Terraform gestiona.

```hcl
# Crear una instancia EC2
resource "aws_instance" "example" {
  ami           = "ami-12345678"
  instance_type = "t2.micro"
  
  tags = {
    Name = "ExampleInstance"
  }
}
```

### Data Sources
Los data sources permiten obtener información sobre recursos existentes.

```hcl
# Obtener información de una AMI
data "aws_ami" "ubuntu" {
  most_recent = true
  owners      = ["099720109477"] # Canonical
  
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"]
  }
}
```

## Sintaxis básica

### Variables
```hcl
# variables.tf
variable "instance_type" {
  description = "Tipo de instancia EC2"
  type        = string
  default     = "t2.micro"
}

variable "environment" {
  description = "Ambiente de despliegue"
  type        = string
}
```

### Outputs
```hcl
# outputs.tf
output "instance_id" {
  description = "ID de la instancia creada"
  value       = aws_instance.example.id
}

output "public_ip" {
  description = "IP pública de la instancia"
  value       = aws_instance.example.public_ip
}
```

## Comandos básicos

```bash
# Inicializar Terraform
terraform init

# Planificar cambios
terraform plan

# Aplicar cambios
terraform apply

# Destruir infraestructura
terraform destroy

# Mostrar estado
terraform show

# Listar recursos
terraform state list
```

## Casos de uso

- Gestión de infraestructura en la nube
- Automatización de despliegues
- Gestión de configuraciones
- Multi-cloud deployments

## Mejores prácticas

- Usar versionado de código
- Separar configuración por ambientes
- Utilizar módulos reutilizables
- Implementar políticas de seguridad
- Documentar configuraciones

## Próximos pasos

En las siguientes secciones exploraremos:

- Módulos de Terraform
- Workspaces y estados remotos
- Integración con CI/CD
- Políticas con Sentinel
- Terraform Cloud

## Referencias

### Terraform (HashiCorp)
- **Sitio web oficial:** [terraform.io](https://www.terraform.io/)
- **Documentación:** [developer.hashicorp.com/terraform](https://developer.hashicorp.com/terraform)
- **GitHub:** [github.com/hashicorp/terraform](https://github.com/hashicorp/terraform)
- **Registry:** [registry.terraform.io](https://registry.terraform.io/)

### OpenTofu
- **Sitio web oficial:** [opentofu.org](https://opentofu.org/)
- **Documentación:** [opentofu.org/docs](https://opentofu.org/docs)
- **GitHub:** [github.com/opentofu/opentofu](https://github.com/opentofu/opentofu)
- **Registry:** [registry.opentofu.org](https://registry.opentofu.org/)
- **Migración:** [opentofu.org/docs/intro/migration](https://opentofu.org/docs/intro/migration)

### Comunidad

### Videos tutoriales

<div style="position: relative; padding-bottom: 56.25%; height: 0; overflow: hidden; max-width: 100%; height: auto;">
  <iframe src="https://www.youtube.com/embed/h970ZBgKINM" frameborder="0" allowfullscreen style="position: absolute; top: 0; left: 0; width: 100%; height: 100%;"></iframe>
</div>

*Video: Terraform desde cero - Infraestructura como Código completa*

- **Reddit:** [r/terraform](https://www.reddit.com/r/terraform/), [r/opentofu](https://www.reddit.com/r/opentofu/)
- **Discord:** [discord.gg/hashicorp](https://discord.gg/hashicorp)
- **Foros oficiales:** [discuss.hashicorp.com](https://discuss.hashicorp.com/)

### Artículos y comparativas
- **Análisis de licencias:** [hashicorp.com/blog/announcing-hashicorp-license-v2](https://www.hashicorp.com/blog/announcing-hashicorp-license-v2)
- **Nacimiento de OpenTofu:** [opentofu.org/blog/opentofu-announcement](https://opentofu.org/manifesto/)

---

!!! tip "¿Buscas comandos rápidos?"
    Consulta nuestras **[Recetas rápidas](../recipes.md#terraform)** para comandos copy-paste comunes.

!!! warning "¿Problemas con Terraform?"
    Revisa nuestra **[sección de troubleshooting](../../troubleshooting.md)** para soluciones a errores comunes.
- [Tutorial: Primeros pasos con Terraform](https://developer.hashicorp.com/terraform/tutorials/aws-get-started/infrastructure-as-code)
- [Guía de instalación rápida](https://developer.hashicorp.com/terraform/install)
- [Tutorial interactivo](https://learn.hashicorp.com/terraform)
