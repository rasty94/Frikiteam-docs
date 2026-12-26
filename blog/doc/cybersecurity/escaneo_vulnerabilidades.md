---
title: "Trivy te saca una lista enorme de CVE: cómo decidir qué arreglas"
description: "Filtrar lo que tiene parche, reconstruir antes de investigar, apuntar las excepciones con caducidad y volver a escanear lo que ya está publicado."
updated: 2026-12-26
---

Pasas [Trivy](https://trivy.dev/docs/latest/) por una imagen por primera vez y la pantalla se llena. Cientos de líneas, muchas de paquetes que no sabías que estaban ahí. La reacción habitual es cerrar la terminal y volver otro día.

No hace falta leerlo todo. Hay un orden que reduce la lista a algo que se puede trabajar.

Para instalarlo, `brew install trivy` en macOS o el [método oficial para tu sistema](https://trivy.dev/docs/latest/getting-started/installation/). Fija la versión en tus pipelines: en marzo de 2026 se [distribuyeron binarios e imágenes maliciosas](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) del propio escáner con credenciales robadas.

## Primero, lo que puedes arreglar hoy

```bash
trivy image miimagen:1.0
trivy image --severity HIGH,CRITICAL --ignore-unfixed miimagen:1.0
```

La primera orden da la foto completa. La segunda se queda con lo grave que ya tiene una versión corregida, y esa es tu lista de trabajo. Lo que no tiene parche no desaparece ni deja de importar, pero no se resuelve actualizando.

Si lo que te preocupa es un contenedor que ya está en marcha, escanea la imagen exacta con la que se creó:

```bash
trivy image "$(docker inspect --format '{{.Image}}' mi-contenedor)"
```

## Reconstruye antes de investigar

Buena parte de los hallazgos suele venir de la imagen base y de sus paquetes, no de tu código. Antes de estudiar CVE uno por uno, construye de nuevo sin reutilizar nada:

```bash
docker build --pull --no-cache -t miimagen:1.1 .
```

`--pull` baja la versión actual de la base y `--no-cache` obliga a reinstalar los paquetes. Escanea otra vez y compara. Si la base que usas ya no recibe parches, toca cambiar de versión. Y si arrastras paquetes que tu aplicación no usa, quitarlos elimina sus avisos para siempre.

Lo que quede en tus dependencias se arregla donde se declaran, en `go.mod`, `package.json` o el fichero que corresponda. Con `trivy fs .` las revisas sin construir nada.

## Lo que no vas a arreglar, por escrito

Habrá avisos que no apliquen: la función vulnerable no se usa, o el componente nunca recibe datos de fuera. Silenciarlos está bien si queda constancia de por qué y hasta cuándo. Crea `.trivyignore.yaml`, cambiando el identificador de ejemplo por el tuyo:

```yaml
vulnerabilities:
  - id: CVE-2023-2650
    statement: "La aplicación no procesa certificados de terceros"
    expired_at: 2027-03-31
```

```bash
trivy image --ignorefile ./.trivyignore.yaml --show-suppressed miimagen:1.1
```

Pasada la fecha, el aviso vuelve a salir y alguien tiene que mirarlo otra vez. Este [formato YAML](https://trivy.dev/docs/latest/guide/configuration/filtering/) está marcado como experimental, así que hay que indicarlo con `--ignorefile`.

Para ordenar lo que queda, la severidad no lo dice todo. Comprueba si el CVE está en el [catálogo de vulnerabilidades explotadas de CISA](https://www.cisa.gov/known-exploited-vulnerabilities-catalog): si aparece, se está usando en ataques reales y pasa al principio de la cola. Después, lo que esté expuesto a Internet.

## La imagen que ayer estaba limpia

Una imagen publicada no cambia, pero la base de vulnerabilidades sí. Lo que pasó el control al construirse puede tener un fallo crítico conocido un mes después, sin que nadie haya tocado nada. Por eso conviene escanear con horario, además de en cada build:

```yaml
name: rescan
on:
  schedule:
    - cron: "17 6 * * 1"   # lunes, 06:17 UTC

jobs:
  scan:
    runs-on: ubuntu-latest
    steps:
      - uses: aquasecurity/trivy-action@ed142fd0673e97e23eac54620cfb913e5ce36c25 # v0.36.0
        with:
          image-ref: ghcr.io/tu-organizacion/tu-imagen:1.1
          severity: CRITICAL
          ignore-unfixed: true
          exit-code: 1
```

Pon la etiqueta que tengas desplegada de verdad. Si el registro es privado, el job necesitará credenciales. Y asegúrate de que el fallo le llega a alguien: un job en rojo que nadie mira no avisa de nada.

Sin ejecutar en una máquina: comandos y opciones salen de la documentación de Trivy y de su acción.

## Para seguir

Si todavía no bloqueas nada en los pull request, empieza por [un pipeline que falle cuando debe](ci_security_scanning.md). En un clúster, [Trivy Operator](trivy_operator.md) hace este repaso por ti. Las alternativas como Clair y Snyk están en la [página de escaneo de la documentación](https://docs.frikiteam.es/doc/cybersecurity/escaneo_vulnerabilidades/).
