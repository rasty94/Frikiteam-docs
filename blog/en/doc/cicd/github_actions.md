---
title: "Have your tests run on their own on every push, with GitHub Actions"
description: "A Python workflow in a single file, which permissions to give it and how to read it when it fails."
updated: 2026-12-26
---

The tests exist and they pass. On your laptop, when you remember to run them. The first day you push a change in a hurry, you find out it broke something because someone tells you. I have had something break precisely because there were no tests.

GitHub Actions runs them for you on a clean machine every time code arrives. One file in the repository is enough, for example `.github/workflows/tests.yml`:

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

## What that file says

`on` is when: on every push to `main` and on every pull request. Without the branch filter, a branch with an open pull request would trigger two runs for each push.

Under `jobs` there is a single job, which starts on a freshly created Ubuntu machine. Since it has nothing of yours, the steps begin by fetching the code and setting up Python. From there on they are the same commands you would type in your terminal, and `pytest` has to be listed in `requirements.txt`. If one returns an error, the job turns red and the following ones do not run.

That clean machine is part of the point. If the tests pass at home and fail here, it is almost always because you depend on something you have installed and have not declared.

## Two things worth getting right from the start

The `permissions` block limits what the token that Actions hands to the workflow can do. Reading is enough to run tests. If later a job has to publish something, give the permission to that job and not to the whole file.

Every `uses` runs code from another repository inside yours. `@v7` is a tag that its owner can move. In a project with secrets or one that deploys, pin third-party actions to the full commit SHA, which is what [GitHub recommends](https://docs.github.com/en/actions/reference/security/secure-use), and let Dependabot propose the updates.

## Make it block too

A red cross that can be ignored ends up ignored. In the repository settings you can protect `main` and require the `test` job to pass before merging. That is when the workflow stops informing and starts protecting.

When you want to deploy, do it in a second job with `needs: test`, so nothing goes out that has not passed the tests.

The Python version and the test command are what you will have to swap for yours.

## Where to go next

The usual next step is [security scanning in the same pipeline](../cybersecurity/ci_security_scanning.md). The documentation deployment example is on the [GitHub Actions page](https://docs.frikiteam.es/en/doc/cicd/github_actions/).
