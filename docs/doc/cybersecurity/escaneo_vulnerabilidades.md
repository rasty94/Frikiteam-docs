---
title: "Escaneo de Vulnerabilidades"
description: "Escaneo de vulnerabilidades en imágenes Docker, contenedores y dependencias con Trivy, Clair y Snyk integrados en CI/CD."
tags: ['cybersecurity', 'vulnerability-scanning']
updated: 2027-01-02
difficulty: intermediate
estimated_time: 5 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Linux intermedio"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

## El problema

Una imagen Docker que ayer estaba limpia puede arrastrar hoy un CVE crítico en OpenSSL o en una dependencia transitiva que nadie tocó. Si no escaneas antes de desplegar —y de forma periódica en el registro—, acabas enterándote tarde. Vamos a ver cómo detectar vulnerabilidades en imágenes, contenedores y dependencias con Trivy, Clair y Snyk, y cómo integrarlo en CI/CD para cortar el paso a tiempo.

## Prerrequisitos

- Conocimientos básicos de Docker y contenedores.
- Acceso a un entorno con Docker instalado.
- Familiaridad con pipelines CI/CD (GitHub Actions, GitLab CI).

## Herramientas Principales

### Trivy

Escáner rápido y versátil para vulnerabilidades en contenedores, imágenes, filesystem y repositorios.

#### Instalación

```bash
# Usando brew (macOS)
brew install trivy

# O el script oficial, con la versión fijada
curl -sfL https://raw.githubusercontent.com/aquasecurity/trivy/main/contrib/install.sh \
  | sudo sh -s -- -b /usr/local/bin v0.77.0
```

#### Uso Básico

```bash
# Escanear imagen Docker
trivy image nginx:latest

# Escanear la imagen de un contenedor en marcha
trivy image "$(docker inspect --format '{{.Image}}' my-container)"

# Escanear filesystem
trivy fs /path/to/project

# Salida en JSON
trivy image --format json --output results.json nginx:latest
```

#### Integración en CI/CD

```yaml
# .github/workflows/security-scan.yml
name: Security Scan
on: [push]
jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - name: Run Trivy
        uses: aquasecurity/trivy-action@ed142fd0673e97e23eac54620cfb913e5ce36c25 # v0.36.0
        with:
          scan-type: 'fs'
          scan-ref: '.'
          severity: 'CRITICAL,HIGH'
          exit-code: '1'   # sin exit-code el paso termina bien aunque encuentre vulnerabilidades
```

### Clair

Escáner estático de vulnerabilidades en imágenes de contenedores, desarrollado por Red Hat.

#### Instalación y Uso

Clair requiere una base de datos PostgreSQL y es más complejo de configurar. Se recomienda usar Trivy para casos simples.

La puesta en marcha (PostgreSQL más un fichero de configuración) está en la [guía oficial](https://github.com/quay/clair/blob/main/Documentation/howto/getting_started.md); cada release incluye además el cliente `clairctl`.

### Snyk

Herramienta comercial con versión gratuita, escanea vulnerabilidades en código, dependencias y contenedores.

#### Instalación

```bash
npm install -g snyk
snyk auth  # Autenticarse
```

#### Uso

```bash
# Escanear dependencias
snyk test

# Escanear imagen Docker
snyk container test nginx:latest

# Monitorizar proyecto
snyk monitor
```

## Mejores Prácticas

- **Escaneo Regular:** Integrar en pipelines para cada commit/PR.
- **Falsos Positivos:** Configurar excepciones para vulnerabilidades no aplicables.
- **Actualizaciones:** Mantener imágenes base actualizadas.
- **SBOM:** Generar Software Bill of Materials para rastreo.

## Ejemplos Avanzados

### Script de escaneo completo

```text
#!/bin/bash
# scan.sh

echo "Escaneando vulnerabilidades..."

failed=0

# Trivy en imágenes
for image in $(docker images --format "{{.Repository}}:{{.Tag}}" | grep -v '<none>'); do
  echo "Escaneando $image"
  trivy image "$image" --exit-code 1 --no-progress || failed=1
done

# Snyk en dependencias
if [ -f "package.json" ]; then
  snyk test --severity-threshold=high || failed=1
fi

echo "Escaneo completado"
exit "$failed"
```

## Referencias

- [Trivy Documentation](https://aquasecurity.github.io/trivy/)
- [Clair Documentation](https://quay.github.io/clair/)
- [Snyk CLI](https://docs.snyk.io/snyk-cli)
- [OWASP Vulnerability Scanning](https://owasp.org/www-community/Vulnerability_Scanning_Tools)
- [CI Security Scanning: SAST, DAST y Contenedores](ci_security_scanning.md)
- [Trivy Operator: Escaneo Continuo en Kubernetes](trivy_operator.md)
- [Hardening de Servidores Linux](hardening_linux.md)
- [Pentesting Básico: metodología de ethical hacking para auditar tu propia infraestructura](pentesting_basico.md)