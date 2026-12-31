---
title: "Supply Chain Security: SBOM, SLSA and Image Signing"
description: "What is inside every image you deploy, which flaws it has, who built it and whether the cluster checks it: Syft, Grype, Cosign and Kyverno."
updated: 2026-12-31
tags: ['cybersecurity', 'supply-chain']
difficulty: intermediate
estimated_time: 10 min
category: Cybersecurity
status: published
last_reviewed: 2026-12-14
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Software supply chain security

## The problem

You can harden a server down to the last setting and still deploy compromised code: all it takes is someone tampering with a base image, a dependency or the CI *runner* that builds your images. The server will do exactly what you ask, with an image that is not the one you think.

Securing the supply chain means being able to answer four questions about every image you deploy:

| Question | Answer | Tool |
|---|---|---|
| What is inside? | An inventory of packages (SBOM) | Syft |
| Which known flaws does it have? | A scan against vulnerability databases | Grype or Trivy |
| Who built it? | A signature tied to your CI, in a public log | Cosign (Sigstore) |
| Does anyone check it at deploy time? | A policy that rejects what is not signed | Kyverno |

This page goes through the four in that order. You can stop after the second and you will already have gained a lot; the third and fourth are the ones that close the door.

!!! note "Versions"
    The commands and the policy follow the documentation of Syft, Grype, Cosign 3.1 and Kyverno 1.20 (December 2026). Check the versions you use.

## 1. What is inside the image: SBOM with Syft

An SBOM (*Software Bill of Materials*) is the list of everything in the image: system packages, libraries, versions. Without one, when a serious vulnerability comes out, the question "are we affected?" gets answered by hand, image by image.

```bash
# CycloneDX format; Syft can also output SPDX (-o spdx-json)
syft scan myregistry.example.com/myapp:1.2.3 -o cyclonedx-json > sbom.json
```

Generate it in the same *pipeline* that builds the image and keep it with the image (in step 3 we attach it, signed).

## 2. Which known flaws it has: scanning

With the SBOM in hand, Grype matches it against vulnerability databases without pulling the image again:

```bash
# Fails (non-zero exit code) if anything is high or critical
grype sbom:./sbom.json --fail-on high
```

Trivy does the same and also checks the repository for secrets and dangerous configuration:

```bash
trivy image --severity HIGH,CRITICAL myregistry.example.com/myapp:1.2.3
trivy fs --scanners vuln,secret,misconfig .
```

Put one of them in CI with the threshold at "high": if you set it to "medium" from day one, CI will be red all the time and you will end up ignoring it. How to integrate it in detail is in [CI Security Scanning](ci_security_scanning.md).

## 3. Who built it: signing with Cosign

Signing an image lets you check later that your CI built it and nobody else. With Cosign you do not need to manage keys: in *keyless* mode, CI identifies itself with its OIDC token, Sigstore issues a certificate valid for a few minutes tied to that identity, and the signature is recorded in Rekor, a public log that cannot be rewritten.

In GitHub Actions, the *job* needs permission to request that token:

```yaml
permissions:
  contents: read
  packages: write
  id-token: write   # the OIDC token Cosign signs with
```

Always sign by *digest*, never by tag: a tag can be moved to another image, a *digest* cannot.

```bash
# Cosign uses the registry credentials you already have (docker login)
cosign sign --yes myregistry.example.com/myapp@sha256:<digest>

# Attach the SBOM to the image, signed just like it
cosign attest --yes --type cyclonedx --predicate sbom.json \
  myregistry.example.com/myapp@sha256:<digest>
```

To verify, you have to say **who** must have signed: the exact *workflow* and the token issuer. Checking only "that there is a signature" is useless, because anyone can sign with their own account.

```bash
cosign verify myregistry.example.com/myapp@sha256:<digest> \
  --certificate-identity "https://github.com/org/repo/.github/workflows/release.yml@refs/heads/main" \
  --certificate-oidc-issuer "https://token.actions.githubusercontent.com"
```

## 4. Making the cluster check it: Kyverno

Signing is pointless if nobody looks at the signature before the container starts. In Kubernetes that is the job of an admission controller. This Kyverno policy, adapted from the official example, requires `myapp` images to be signed by the release *workflow*:

```yaml
apiVersion: policies.kyverno.io/v1
kind: ImageValidatingPolicy
metadata:
  name: signed-images
spec:
  # Only report at first; when the report comes out clean, change it to [Deny]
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
    message: The image must be signed by the release workflow.
```

All three `glob` entries are needed: Kyverno compares them with the image text exactly as it appears in the Pod. With `myapp:*` alone, an image referenced by digest (`myapp@sha256:…`) or without a tag does not match, and gets in without anyone checking its signature.

Start in `Audit`: that way you see what would have been rejected (third-party images, old unsigned deployments) without breaking anything. When the report comes out clean, switch to `Deny`.

## SLSA, in a few words

SLSA is a scale for how much you can trust the way an artifact was built. In version 1.0, the *build* levels are:

| Level | What it requires |
|---|---|
| L1 | Provenance exists that describes how it was built |
| L2 | The build runs on a hosted platform that signs that provenance |
| L3 | The platform isolates each build and protects the signing key |

Note: signing the image (step 3) is not the same as provenance. The signature says who built it; provenance says how and from which code, and for L2 the CI platform itself has to generate and sign it. The higher levels depend mostly on that platform, not on your *pipeline*: do not obsess over the number before you have the four steps working.

## Where to start

1. Scanning in CI with a high threshold (step 2). It prevents the most for what it costs.
2. An SBOM for every release (step 1).
3. *Keyless* signing and manual verification (step 3).
4. Kyverno in `Audit` and, when it stops reporting, in `Deny` (step 4).

## References

- [Syft](https://github.com/anchore/syft)
- [Grype](https://github.com/anchore/grype)
- [Trivy: documentation](https://trivy.dev/latest/docs/)
- [Sigstore: signing with cosign](https://docs.sigstore.dev/cosign/signing/overview/)
- [Kyverno: ImageValidatingPolicy](https://kyverno.io/docs/policy-types/image-validating-policy/)
- [SLSA 1.0: levels](https://slsa.dev/spec/v1.0/levels)
- [CI Security Scanning: SAST, DAST and Containers](ci_security_scanning.md)
- [Trivy Operator: Continuous Scanning in Kubernetes](trivy_operator.md)
- [Docker — Security: hardening, secrets and scanning](../docker/docker_security.md)
