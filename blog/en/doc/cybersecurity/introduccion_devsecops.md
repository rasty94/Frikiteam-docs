---
title: "Security in the pipeline: which check to add first"
description: "Getting started with DevSecOps without turning on ten scanners at once: dependencies, code analysis and how to keep warnings from being ignored."
updated: 2026-12-26
---

The security review arrives the day before release, finds twenty things and you have to choose between delaying delivery or shipping knowing they are there. It almost always ships.

DevSecOps means moving those checks to the moment code is written and built, when fixing something costs one commit, and not leaving them to the security team alone. The temptation is to switch on every scanner that exists at once. The result is usually a mountain of warnings nobody reads.

## Start with dependencies

A good share of the code you deploy wasn't written by you. Software composition analysis (SCA) compares your libraries with published vulnerabilities, and it is the first thing I would turn on: it doesn't touch your code and the fix is often just bumping a version.

On GitHub, [Dependabot alerts](https://docs.github.com/en/code-security/concepts/supply-chain-security/about-dependabot-alerts) are enabled in the repository settings, without writing any pipeline. If you also want it to open the updates itself, a `.github/dependabot.yml` is enough:

```yaml
version: 2
updates:
  - package-ecosystem: npm
    directory: /
    schedule:
      interval: weekly
```

## Then the code and the image

Static analysis (SAST), with SonarQube or similar, looks for dangerous patterns in what you write. This workflow combines it with OWASP Dependency-Check, which also leaves you a report of its own on dependencies:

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

Before copying it: SonarQube needs the token and a `sonar-project.properties` file in the repository, and Dependency-Check [is painfully slow without an NVD API key](https://github.com/dependency-check/DependencyCheck). Also, `@main` means you run whatever is on that branch today. A third-party action has access to your pipeline, so in a real project [pin it to a commit SHA](https://docs.github.com/en/actions/reference/security/secure-use).

If you publish containers, the next step is scanning the image, with Trivy for example. Tests against the running application (DAST, with OWASP ZAP) I would leave until there is a stable test environment.

## Making a warning worth something

A check that always fails ends up disabled, and one that never blocks ends up ignored. At first, let the pipeline report without breaking anything and look at what comes out. Once you have cleaned up what was already there, make it fail only on new, serious findings that have a fix. Whatever you accept as risk, write it down with a reason and a date to look at it again.

Someone has to own those warnings. If they land in a channel where everyone assumes someone else reads them, it doesn't matter which tool you picked.

The pipeline has not been tested on a repository. It was reviewed against each action's documentation.

## Where to go next

For a closer look at the scanners, continue with [security scanning in CI](ci_security_scanning.md). The phases and tools as a whole are in the [introduction to DevSecOps](https://docs.frikiteam.es/en/doc/cybersecurity/introduccion_devsecops/).
