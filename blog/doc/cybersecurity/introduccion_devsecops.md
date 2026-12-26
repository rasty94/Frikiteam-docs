---
title: "Seguridad en el pipeline: qué control poner primero"
description: "Empezar con DevSecOps sin activar diez escáneres a la vez: dependencias, análisis de código y cómo evitar que los avisos se ignoren."
updated: 2026-12-26
---

La revisión de seguridad llega la víspera de publicar, encuentra veinte cosas y hay que elegir entre retrasar la entrega o salir sabiendo que están ahí. Casi siempre se sale.

DevSecOps consiste en mover esas comprobaciones al momento en que se escribe y se compila el código, cuando arreglar algo cuesta un commit, y en que no sean solo cosa del equipo de seguridad. La tentación es encender de golpe todos los escáneres que existen. El resultado suele ser una montaña de avisos que nadie mira.

## Empieza por las dependencias

Buena parte del código que despliegas no lo has escrito tú. El análisis de composición (SCA) compara tus librerías con las vulnerabilidades publicadas, y es lo primero que activaría: no toca tu código y el arreglo muchas veces es subir una versión.

En GitHub, [las alertas de Dependabot](https://docs.github.com/en/code-security/concepts/supply-chain-security/about-dependabot-alerts) se activan en los ajustes del repositorio, sin escribir ningún pipeline. Si además quieres que abra las actualizaciones él, basta un `.github/dependabot.yml`:

```yaml
version: 2
updates:
  - package-ecosystem: npm
    directory: /
    schedule:
      interval: weekly
```

## Después, el código y la imagen

El análisis estático (SAST), con SonarQube o similar, busca patrones peligrosos en lo que escribes. Este flujo lo junta con OWASP Dependency-Check, que además de las dependencias deja un informe propio:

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
          SONAR_TOKEN: ${{ secrets.SONAR_TOKEN }}
      - name: Dependency check
        uses: dependency-check/Dependency-Check_Action@main
        with:
          project: my-app
          path: .
          format: HTML
```

Antes de copiarlo: SonarQube necesita el token y un fichero `sonar-project.properties` en el repositorio, y Dependency-Check [va lentísimo sin una clave de API del NVD](https://github.com/dependency-check/DependencyCheck). Además, `@main` significa que ejecutas lo que haya hoy en esa rama. Una acción de terceros tiene acceso a tu pipeline, así que en un proyecto real [fíjala al SHA de un commit](https://docs.github.com/en/actions/reference/security/secure-use).

Si publicas contenedores, el siguiente paso es escanear la imagen, con Trivy por ejemplo. Las pruebas contra la aplicación en marcha (DAST, con OWASP ZAP) las dejaría para cuando haya un entorno de pruebas estable.

## Que un aviso sirva para algo

Un control que siempre falla acaba desactivado, y uno que nunca bloquea acaba ignorado. Al principio, deja que el pipeline informe sin romper nada y revisa qué sale. Cuando hayas limpiado lo que ya había, haz que falle solo ante hallazgos nuevos y graves que tengan arreglo. Lo que aceptes como riesgo, apúntalo con un motivo y una fecha para volver a mirarlo.

Alguien tiene que ser dueño de esos avisos. Si llegan a un canal donde todos suponen que otro los lee, da igual la herramienta que hayas elegido.

El pipeline no está probado en un repositorio. Está revisado contra la documentación de cada acción.

## Para seguir

Para ver los escáneres con más detalle, sigue con [el escaneo de seguridad en CI](ci_security_scanning.md). Las fases y herramientas en conjunto están en la [introducción a DevSecOps](https://docs.frikiteam.es/doc/cybersecurity/introduccion_devsecops/).
