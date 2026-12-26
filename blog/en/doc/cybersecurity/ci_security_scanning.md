---
title: "A pull request with a security flaw shouldn't be mergeable"
description: "A GitHub Actions workflow with Semgrep, Trivy and Checkov that really fails when it finds something, plus the setting that blocks the merge."
updated: 2026-12-26
---

You added a scanner to the pipeline. It has been green since day one and that feels reassuring, until you open the log and see it has been listing critical vulnerabilities for weeks. The job found them, wrote them down and finished successfully.

It is the easiest mistake to make, because several of these tools don't return an error unless you ask them to. Let's set up three checks for a repository with code, a `Dockerfile` and some infrastructure as code, and make sure all three know how to say no.

## The workflow

Save it as `.github/workflows/security.yml`:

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

[Semgrep](https://semgrep.dev/docs/) reads your code looking for dangerous patterns, [Trivy](https://github.com/aquasecurity/trivy-action) looks at the packages in the image you just built and [Checkov](https://github.com/bridgecrewio/checkov-action) reviews Terraform, manifests and the `Dockerfile` itself.

## The lines that make it fail

In Semgrep it is `--error`. Without it, `semgrep scan` succeeds even when there are findings.

In Trivy it is `exit-code: 1`. And there is a catch when you combine it with SARIF: by default the action includes every severity in that format, ignoring your filter. `limit-severities-for-sarif` brings it back to what you asked for.

`ignore-unfixed` leaves out what has no patch yet. Blocking a change over something nobody can fix only teaches the team to bypass the control.

Checkov already fails on its own.

Since the steps can now fail, the report upload carries `if: always()`. Without it, the one day you care about reading the SARIF is the day it doesn't get uploaded. Results show up in the Security tab; on private repositories that [requires GitHub Code Security](https://docs.github.com/en/code-security/code-scanning/integrating-with-code-scanning/uploading-a-sarif-file-to-github), and without it you can drop the upload and stick with the log.

## Failing is not blocking

A red check does not stop anyone from pressing the merge button. For that, create a rule on `main` in the repository settings that [requires the checks](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets#require-status-checks-to-pass-before-merging) `sast`, `containers` and `iac`.

Before turning it on, let the workflow run for a few days and see what comes out. In a repository with some history it is normal for the first pass to find quite a lot. I would start by requiring only `CRITICAL` with a patch and tighten later. Exceptions get a reason and an expiry date.

## Actions are dependencies too

Trivy is pinned to a commit rather than a tag on purpose. In March 2026 [the `trivy-action` tags were rewritten](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) to point at code that stole credentials. A tag can be moved; a SHA cannot. You can do the same with the rest and let Dependabot propose the updates.

What this workflow doesn't cover is the running application. That is what dynamic analysis is for, for instance the [ZAP baseline](https://www.zaproxy.org/docs/docker/baseline-scan/), which you run against a test environment of your own after deploying, never against other people's sites.

The workflow has not been run: it was reviewed against each action's documentation. Try it on a branch first.

## Where to go next

When the report comes back full, it is time to [decide what to fix first](escaneo_vulnerabilidades.md). The ZAP example is in the [CI/CD scanning page of the documentation](https://docs.frikiteam.es/en/doc/cybersecurity/ci_security_scanning/).
