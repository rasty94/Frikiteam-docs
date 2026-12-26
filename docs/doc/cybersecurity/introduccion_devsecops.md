---
title: "Introducción a Ciberseguridad en DevOps"
description: "Fundamentos de DevSecOps: cómo integrar la seguridad en cada fase del ciclo de vida sin frenar los despliegues."
tags: ['cybersecurity', 'devsecops', 'devops']
updated: 2026-12-26
difficulty: intermediate
estimated_time: 2 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Linux intermedio"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

## Resumen

Esta guía introduce los conceptos básicos de DevSecOps, la integración de prácticas de seguridad en el ciclo de vida de desarrollo de software (DevOps). Explica cómo incorporar la seguridad desde el inicio, en lugar de tratarla como un paso separado al final.

## Prerrequisitos

- Conocimientos básicos de DevOps (CI/CD, contenedores, infraestructura como código).
- Familiaridad con conceptos de seguridad informática (autenticación, encriptación, vulnerabilidades).

## ¿Qué es DevSecOps?

DevSecOps es una evolución de DevOps que integra la seguridad ("Sec") en cada etapa del proceso de desarrollo. En lugar de "shift left" para testing, DevSecOps aplica "shift left" a la seguridad, incorporándola desde la planificación y codificación, no solo en producción.

### Principios clave

- **Seguridad como responsabilidad compartida:** Todos los equipos (desarrollo, operaciones, seguridad) son responsables de la seguridad.
- **Automatización:** Escaneos de seguridad automatizados en pipelines CI/CD.
- **Cultura de seguridad:** Entrenamiento continuo y conciencia en el equipo.

## Integración en Pipelines CI/CD

### Etapas típicas

1. **Planificación:** Análisis de riesgos y definición de requisitos de seguridad.
2. **Codificación:** Uso de herramientas como SAST (Static Application Security Testing) para revisar código.
3. **Build/Test:** Escaneo de dependencias (SCA), pruebas de seguridad en contenedores.
4. **Despliegue:** Verificación de configuraciones seguras, compliance checks.
5. **Monitoreo:** Detección continua de amenazas en producción.

### Herramientas comunes

- **SAST:** SonarQube, Checkmarx.
- **DAST:** OWASP ZAP, Burp Suite.
- **SCA:** Snyk, Dependabot.
- **Escaneo de contenedores:** Trivy, Clair.

## Beneficios

- Reducción de vulnerabilidades en producción.
- Menor costo de corrección (más barato arreglar temprano).
- Mayor velocidad de entrega sin sacrificar seguridad.
- Mejora la confianza en el producto.

## Ejemplos

### Pipeline básico con GitHub Actions

```yaml
name: DevSecOps Pipeline
on: [push]
permissions:
  contents: read
jobs:
  security-scan:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0
      - name: Run SAST
        uses: SonarSource/sonarqube-scan-action@v9
        env:
          SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }} # además, necesita sonar-project.properties
      - name: Dependency check
        uses: dependency-check/Dependency-Check_Action@main # en un proyecto real, fija el SHA de un commit
        with:
          project: my-app
          path: .
          format: HTML
```

## Referencias

- [OWASP DevSecOps Guideline](https://owasp.org/www-project-devsecops-guideline/)
- Libros: "The DevOps Handbook" (incluye capítulos de seguridad).
- [Principios de Seguridad](principios_seguridad.md)
