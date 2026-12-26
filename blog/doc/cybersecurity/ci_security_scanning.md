---
title: "Un pull request con un fallo de seguridad no debería poder fusionarse"
description: "Un workflow de GitHub Actions con Semgrep, Trivy y Checkov que falla de verdad cuando encuentra algo, y el ajuste que impide fusionar."
updated: 2026-12-26
---

Has añadido un escáner al pipeline. Sale en verde desde el primer día y da tranquilidad, hasta que abres el log y ves que lleva semanas listando vulnerabilidades críticas. El job las encontraba, las escribía y terminaba bien.

Es el fallo más fácil de cometer, porque varias de estas herramientas no devuelven error salvo que se lo pidas. Vamos a montar tres comprobaciones para un repositorio con código, un `Dockerfile` y algo de infraestructura como código, y a asegurarnos de que las tres sepan decir que no.

## El workflow

Guárdalo en `.github/workflows/security.yml`:

```yaml
name: security-scan
on:
  pull_request:
    branches: [ main ]

permissions:
  contents: read
  security-events: write

jobs:
  sast:
    runs-on: ubuntu-latest
    container:
      image: semgrep/semgrep
    steps:
      - uses: actions/checkout@v7
      - run: semgrep scan --config p/ci --error --sarif --output semgrep.sarif
      - uses: github/codeql-action/upload-sarif@v4
        if: always()
        with:
          sarif_file: semgrep.sarif

  containers:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - run: docker build -t myapp:${{ github.sha }} .
      - uses: aquasecurity/trivy-action@ed142fd0673e97e23eac54620cfb913e5ce36c25 # v0.36.0
        with:
          image-ref: myapp:${{ github.sha }}
          severity: CRITICAL
          ignore-unfixed: true
          exit-code: 1
          format: sarif
          output: trivy.sarif
          limit-severities-for-sarif: true
      - uses: github/codeql-action/upload-sarif@v4
        if: always()
        with:
          sarif_file: trivy.sarif

  iac:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: bridgecrewio/checkov-action@v12
        with:
          directory: .
          output_format: sarif
          output_file_path: results.sarif
      - uses: github/codeql-action/upload-sarif@v4
        if: always()
        with:
          sarif_file: results.sarif
```

[Semgrep](https://semgrep.dev/docs/) lee tu código buscando patrones peligrosos, [Trivy](https://github.com/aquasecurity/trivy-action) mira los paquetes de la imagen que acabas de construir y [Checkov](https://github.com/bridgecrewio/checkov-action) revisa Terraform, manifiestos y el propio `Dockerfile`.

## Las líneas que hacen que falle

En Semgrep es `--error`. Sin él, `semgrep scan` termina con éxito aunque haya hallazgos.

En Trivy es `exit-code: 1`. Y hay una trampa al combinarlo con SARIF: la acción incluye por defecto todas las severidades en ese formato, ignorando tu filtro. `limit-severities-for-sarif` lo devuelve a lo que pediste.

`ignore-unfixed` deja fuera lo que todavía no tiene parche. Bloquear un cambio por algo que nadie puede arreglar solo enseña al equipo a saltarse el control.

Checkov ya falla por su cuenta.

Como ahora los pasos pueden fallar, la subida del informe lleva `if: always()`. Sin eso, el único día que te interesa leer el SARIF es el día que no se sube. Los resultados aparecen en la pestaña Security; en repositorios privados eso [requiere GitHub Code Security](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/uploading-a-sarif-file-to-github), y sin él puedes quitar la subida y quedarte con el log.

## Fallar no es bloquear

Un check en rojo no impide pulsar el botón de fusionar. Para eso, en la configuración del repositorio crea una regla sobre `main` que [exija los checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#require-status-checks-to-pass-before-merging) `sast`, `containers` e `iac`.

Antes de activarla, deja correr el workflow unos días y mira qué sale. En un repositorio con historia es normal que la primera pasada encuentre bastante. Yo empezaría exigiendo solo `CRITICAL` con parche y endureciendo después. Las excepciones, con motivo y fecha de caducidad.

## Las acciones también son dependencias

Trivy está fijada a un commit y no a una etiqueta a propósito. En marzo de 2026 [reescribieron las etiquetas de `trivy-action`](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) para que apuntaran a código que robaba credenciales. Una etiqueta se puede mover; un SHA no. Puedes hacer lo mismo con el resto y dejar que Dependabot proponga las actualizaciones.

Lo que no cubre este workflow es la aplicación en marcha. Para eso está el análisis dinámico, por ejemplo el [baseline de ZAP](https://www.zaproxy.org/docs/docker/baseline-scan/), que se lanza contra un entorno de pruebas tuyo después de desplegar, nunca contra sitios ajenos.

El workflow está sin ejecutar: se ha revisado contra la documentación de cada acción. Estrénalo en una rama.

## Para seguir

Cuando el informe venga lleno, toca [decidir qué arreglar primero](escaneo_vulnerabilidades.md). El ejemplo con ZAP está en la [página de escaneo en CI/CD de la documentación](https://docs.frikiteam.es/doc/cybersecurity/ci_security_scanning/).
