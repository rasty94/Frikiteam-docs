---
title: "Que los tests se ejecuten solos en cada push, con GitHub Actions"
description: "Un workflow de Python en un solo fichero, qué permisos darle y cómo leerlo cuando falla."
updated: 2026-12-26
---

Los tests existen y pasan. En tu portátil, cuando te acuerdas de lanzarlos. El primer día que subes un cambio con prisa, te enteras de que rompía algo porque alguien te lo dice.

GitHub Actions los ejecuta por ti en una máquina limpia cada vez que llega código. Basta un fichero en el repositorio, por ejemplo `.github/workflows/tests.yml`:

```yaml
name: tests

on:
  push:
    branches: [main]
  pull_request:

permissions:
  contents: read

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
      - uses: actions/setup-python@v7
        with:
          python-version: "3.13"
          cache: pip
      - run: pip install -r requirements.txt
      - run: pytest
```

## Qué dice ese fichero

`on` es cuándo: en cada push a `main` y en cada pull request. Sin el filtro de rama, una rama con pull request abierto lanzaría dos ejecuciones por cada subida.

Debajo de `jobs` hay un solo trabajo, que arranca en una máquina Ubuntu recién creada. Como no tiene nada tuyo, los pasos empiezan por bajar el código y preparar Python. A partir de ahí son los mismos comandos que escribirías en tu terminal, y `pytest` tiene que figurar en `requirements.txt`. Si uno devuelve error, el trabajo se marca en rojo y los siguientes no se ejecutan.

Esa máquina limpia es parte de la gracia. Si los tests pasan en casa y fallan aquí, casi siempre es que dependes de algo que tienes instalado y no has declarado.

## Dos cosas que conviene dejar bien desde el principio

El bloque `permissions` limita lo que puede hacer el token que Actions entrega al workflow. Para pasar tests basta con leer. Si más adelante un trabajo tiene que publicar algo, dale el permiso a ese trabajo y no a todo el fichero.

Cada `uses` ejecuta código de otro repositorio dentro del tuyo. `@v7` es una etiqueta que su dueño puede mover. En un proyecto con secretos o que despliega, fija las acciones de terceros al SHA completo del commit, que es lo que [recomienda GitHub](https://docs.github.com/en/actions/reference/security/secure-use), y deja que Dependabot proponga las actualizaciones.

## Que además bloquee

Un aspa roja que se puede ignorar acaba ignorada. En los ajustes del repositorio puedes proteger `main` y exigir que el trabajo `test` pase antes de fusionar. Ahí es cuando el workflow deja de informar y empieza a proteger.

Cuando quieras desplegar, hazlo en un segundo trabajo con `needs: test`, para que no salga nada que no haya pasado las pruebas.

El ejemplo no se ha ejecutado tal cual en un repositorio. La versión de Python y el comando de tests son los que tendrás que cambiar por los tuyos.

## Para seguir

El siguiente paso habitual es [analizar la seguridad en el mismo pipeline](../cybersecurity/ci_security_scanning.md). El ejemplo de despliegue de documentación está en la [página de GitHub Actions](https://docs.frikiteam.es/doc/cicd/github_actions/).
