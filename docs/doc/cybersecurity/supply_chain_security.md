---
title: "Supply Chain Security: SBOM, SLSA y Firma de Imágenes"
description: "Qué lleva cada imagen que despliegas, qué fallos tiene, quién la construyó y si el clúster lo comprueba: Syft, Grype, Cosign y Kyverno."
updated: 2026-12-31
tags: ['cybersecurity', 'supply-chain']
difficulty: intermediate
estimated_time: 10 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-14
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Seguridad de la cadena de suministro

## El problema

Puedes endurecer el servidor al milímetro y aun así desplegar código comprometido: basta con que alguien manipule una imagen base, una dependencia o el *runner* de CI que construye tus imágenes. El servidor hará exactamente lo que le pidas, con una imagen que no es la que crees.

Asegurar la cadena de suministro es poder responder a cuatro preguntas sobre cada imagen que despliegas:

| Pregunta | Respuesta | Herramienta |
|---|---|---|
| ¿Qué lleva dentro? | Un inventario de paquetes (SBOM) | Syft |
| ¿Qué fallos conocidos tiene? | Un escaneo contra bases de vulnerabilidades | Grype o Trivy |
| ¿Quién la construyó? | Una firma ligada a tu CI, en un registro público | Cosign (Sigstore) |
| ¿Lo comprueba alguien al desplegar? | Una política que rechaza lo que no está firmado | Kyverno |

Esta página recorre las cuatro en ese orden. Puedes quedarte en la segunda y ya habrás ganado mucho; la tercera y la cuarta son las que cierran la puerta.

!!! note "Versiones"
    Los comandos y la política siguen la documentación de Syft, Grype, Cosign 3.1 y Kyverno 1.20 (diciembre de 2026). Revisa las versiones que uses.

## 1. Qué lleva la imagen: SBOM con Syft

Un SBOM (*Software Bill of Materials*) es la lista de todo lo que hay en la imagen: paquetes del sistema, librerías, versiones. Sin él, cuando sale una vulnerabilidad grave, la pregunta «¿nos afecta?» se responde a mano, imagen por imagen.

```bash
# Formato CycloneDX; Syft también saca SPDX (-o spdx-json)
syft scan myregistry.example.com/myapp:1.2.3 -o cyclonedx-json > sbom.json
```

Genéralo en el mismo *pipeline* que construye la imagen y guárdalo con ella (en el paso 3 lo adjuntamos firmado).

## 2. Qué fallos conocidos tiene: escaneo

Con el SBOM en la mano, Grype lo cruza con las bases de vulnerabilidades sin volver a descargar la imagen:

```bash
# Falla (código de salida distinto de 0) si hay algo de gravedad alta o crítica
grype sbom:./sbom.json --fail-on high
```

Trivy hace lo mismo y además revisa el repositorio en busca de secretos y configuraciones peligrosas:

```bash
trivy image --severity HIGH,CRITICAL myregistry.example.com/myapp:1.2.3
trivy fs --scanners vuln,secret,misconfig .
```

Pon uno de los dos en la CI con el umbral en «alta»: si lo pones en «media» desde el primer día, la CI estará en rojo siempre y acabarás ignorándola. Cómo integrarlo con detalle está en [CI Security Scanning](ci_security_scanning.md).

## 3. Quién la construyó: firma con Cosign

Firmar una imagen permite comprobar después que la construyó tu CI y no otra persona. Con Cosign no hace falta gestionar claves: en modo *keyless*, la CI se identifica con su token OIDC, Sigstore emite un certificado de unos minutos ligado a esa identidad y la firma queda anotada en Rekor, un registro público que no se puede reescribir.

En GitHub Actions, el *job* necesita permiso para pedir ese token:

```yaml
permissions:
  contents: read
  packages: write
  id-token: write   # el token OIDC con el que firma Cosign
```

Firma siempre por *digest*, nunca por etiqueta: una etiqueta se puede mover a otra imagen, un *digest* no.

```bash
# Cosign usa las credenciales del registro que ya tengas (docker login)
cosign sign --yes myregistry.example.com/myapp@sha256:<digest>

# Adjunta el SBOM a la imagen, firmado igual que ella
cosign attest --yes --type cyclonedx --predicate sbom.json \
  myregistry.example.com/myapp@sha256:<digest>
```

Para verificar hay que decir **quién** debe haber firmado: el *workflow* exacto y el emisor del token. Verificar solo «que hay una firma» no sirve, porque cualquiera puede firmar con su propia cuenta.

```bash
cosign verify myregistry.example.com/myapp@sha256:<digest> \
  --certificate-identity "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
```

## 4. Que el clúster lo compruebe: Kyverno

Firmar no sirve de nada si nadie mira la firma antes de arrancar el contenedor. En Kubernetes eso lo hace un controlador de admisión. Esta política de Kyverno, adaptada del ejemplo oficial, exige que las imágenes de `myapp` estén firmadas por el *workflow* de release:

```yaml
apiVersion: policies.kyverno.io/v1
kind: ImageValidatingPolicy
metadata:
  name: imagenes-firmadas
spec:
  # Primero solo avisa; cuando el informe salga limpio, cámbialo a [Deny]
  validationActions: [Audit]
  webhookConfiguration:
    timeoutSeconds: 30
  matchConstraints:
    resourceRules:
    - apiGroups: [""]
      apiVersions: ["v1"]
      operations: ["CREATE", "UPDATE"]
      resources: ["pods"]
  matchImageReferences:
  - glob: myregistry.example.com/myapp
  - glob: myregistry.example.com/myapp:*
  - glob: myregistry.example.com/myapp@*
  attestors:
  - name: release
    cosign:
      keyless:
        identities:
        - issuer: https://token.actions.githubusercontent.com
          subject: https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main
      ctlog:
        url: https://rekor.sigstore.dev
  variables:
  - name: allImages
    expression: >-
      images.?containers.orValue([]) + images.?initContainers.orValue([]) +
      images.?ephemeralContainers.orValue([])
  validations:
  - expression: >-
      variables.allImages.map(image, verifyImageSignatures(image, [attestors.release])).all(count, count > 0)
    message: La imagen tiene que estar firmada por el workflow de release.
```

Los tres `glob` hacen falta: Kyverno los compara con el texto de la imagen tal como viene en el Pod. Solo con `myapp:*`, una imagen referenciada por *digest* (`myapp@sha256:…`) o sin etiqueta no casa, y entra sin que nadie mire su firma.

Empieza en `Audit`: así ves qué se habría rechazado (imágenes de terceros, despliegues antiguos sin firmar) sin tirar nada. Cuando el informe salga limpio, pasa a `Deny`.

## SLSA, en pocas palabras

SLSA es una escala para medir cuánto te puedes fiar de cómo se construyó un artefacto. En su versión 1.0, los niveles de *build* son:

| Nivel | Qué exige |
|---|---|
| L1 | Existe una procedencia (*provenance*) que describe cómo se construyó |
| L2 | El build corre en una plataforma alojada que firma esa procedencia |
| L3 | La plataforma aísla cada build y protege la clave de firma |

Ojo: firmar la imagen (paso 3) no es lo mismo que la procedencia. La firma dice quién la construyó; la procedencia, cómo y a partir de qué código, y para L2 la tiene que generar y firmar la propia plataforma de CI. Los niveles altos dependen sobre todo de esa plataforma, no de tu *pipeline*: no te obsesiones con el número antes de tener los cuatro pasos funcionando.

## Por dónde empezar

1. Escaneo en la CI con umbral alto (paso 2). Es lo que más evita por lo que cuesta.
2. SBOM en cada release (paso 1).
3. Firma *keyless* y verificación a mano (paso 3).
4. Kyverno en `Audit` y, cuando no dé avisos, en `Deny` (paso 4).

## Referencias

- [Syft](https://github.com/anchore/syft)
- [Grype](https://github.com/anchore/grype)
- [Trivy: documentación](https://trivy.dev/latest/docs/)
- [Sigstore: firmar con cosign](https://docs.sigstore.dev/cosign/signing/overview/)
- [Kyverno: ImageValidatingPolicy](https://kyverno.io/docs/policy-types/image-validating-policy/)
- [SLSA 1.0: niveles](https://slsa.dev/spec/v1.0/levels)
- [CI Security Scanning: SAST, DAST y Contenedores](ci_security_scanning.md)
- [Trivy Operator: Escaneo Continuo en Kubernetes](trivy_operator.md)
- [Docker — Seguridad: hardening, secretos y escaneo](../docker/docker_security.md)
