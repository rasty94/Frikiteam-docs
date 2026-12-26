---
title: "Trivy hands you a huge list of CVEs: how to decide what to fix"
description: "Filter what has a patch, rebuild before investigating, record exceptions with an expiry date and rescan what is already published."
updated: 2026-12-26
---

You run [Trivy](https://trivy.dev/docs/latest/) on an image for the first time and the screen fills up. Hundreds of lines, many about packages you didn't know were there. The usual reaction is to close the terminal and come back another day.

You don't need to read all of it. There is an order that cuts the list down to something you can work with.

To install it, `brew install trivy` on macOS or the [official method for your system](https://trivy.dev/docs/latest/getting-started/installation/). Pin the version in your pipelines: in March 2026 [malicious binaries and images](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) of the scanner itself were distributed using stolen credentials.

## First, what you can fix today

```bash
trivy image miimagen:1.0
trivy image --severity HIGH,CRITICAL --ignore-unfixed miimagen:1.0
```

The first command gives the full picture. The second keeps what is serious and already has a fixed version, and that is your work list. What has no patch doesn't vanish or stop mattering, but updating won't solve it.

If what worries you is a container that is already running, scan the exact image it was created from:

```bash
trivy image "$(docker inspect --format '{{.Image}}' mi-contenedor)"
```

## Rebuild before investigating

A good share of findings usually comes from the base image and its packages, not from your code. Before studying CVEs one by one, build again without reusing anything:

```bash
docker build --pull --no-cache -t miimagen:1.1 .
```

`--pull` fetches the current version of the base and `--no-cache` forces the packages to be reinstalled. Scan again and compare. If the base you use no longer gets patches, it is time to change versions. And if you carry packages your application doesn't use, removing them gets rid of their warnings for good.

What remains in your dependencies gets fixed where they are declared, in `go.mod`, `package.json` or whichever file applies. With `trivy fs .` you check them without building anything.

## What you won't fix, in writing

Some warnings won't apply: the vulnerable function isn't used, or the component never receives outside data. Silencing them is fine as long as it says why and until when. Create `.trivyignore.yaml`, replacing the example identifier with yours:

```yaml
vulnerabilities:
  - id: CVE-2023-2650
    statement: "The application does not process third-party certificates"
    expired_at: 2027-03-31
```

```bash
trivy image --ignorefile ./.trivyignore.yaml --show-suppressed miimagen:1.1
```

After that date the warning shows up again and someone has to look at it once more. This [YAML format](https://trivy.dev/docs/latest/guide/configuration/filtering/) is marked as experimental, so you have to point to it with `--ignorefile`.

To order what is left, severity doesn't tell the whole story. Check whether the CVE is in [CISA's catalog of exploited vulnerabilities](https://www.cisa.gov/known-exploited-vulnerabilities-catalog): if it is, it is being used in real attacks and goes to the front of the queue. Next comes whatever is exposed to the Internet.

## The image that was clean yesterday

A published image doesn't change, but the vulnerability database does. What passed the check when it was built may have a known critical flaw a month later, with nobody having touched anything. That is why it pays to scan on a schedule, as well as on every build:

```yaml
name: rescan
on:
  schedule:
    - cron: "17 6 * * 1"   # Mondays, 06:17 UTC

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

Use the tag you actually have deployed. If the registry is private, the job will need credentials. And make sure the failure reaches someone: a red job nobody looks at warns no one.

Not run on a machine: commands and options come from the documentation of Trivy and its action.

## Where to go next

If you aren't blocking anything on pull requests yet, start with [a pipeline that fails when it should](ci_security_scanning.md). In a cluster, [Trivy Operator](trivy_operator.md) does this review for you. Alternatives such as Clair and Snyk are in the [scanning page of the documentation](https://docs.frikiteam.es/en/doc/cybersecurity/escaneo_vulnerabilidades/).
