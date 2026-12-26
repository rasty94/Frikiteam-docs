---
title: "Catching a broken Mermaid diagram before a reader sees it"
description: "MkDocs builds without complaint even when a diagram has a syntax error. How to render them all with mermaid-cli, locally and in GitHub Actions."
updated: 2026-12-26
---

You add a diagram, `mkdocs build` finishes green and you publish. Days later someone opens the page and there is an error block in its place. One unquoted parenthesis is enough, because MkDocs does not check Mermaid syntax: the diagram is drawn later, in the browser.

To find out earlier you have to draw it yourself. That is what [`mermaid-cli`](https://github.com/mermaid-js/mermaid-cli) does, with its `mmdc` command: if it can generate the image, the syntax is fine.

## One diagram

```bash
npm install -g @mermaid-js/mermaid-cli@12
mmdc -i diagrama.mmd -o diagrama.svg
```

Pin the major version. A new one may accept a different syntax, and you would rather find out when you decide to upgrade. Bear in mind too that the Mermaid version your theme uses in the browser may not be the same as the one in `mmdc`.

## The whole repository

In Frikiteam's, the `validate_mermaid.sh` script walks through `docs/`, pulls every Mermaid block out of every page and hands it to `mmdc`. At the first failure it says which file it is in and exits with an error.

```bash
./validate_mermaid.sh
```

It has a trap worth knowing before you trust it: if `mmdc` is not installed, the script warns, skips validation and exits successfully. Green on your machine may mean nothing was checked. Read the output.

In continuous integration the tool is installed right before validating, on every *push* and *pull request* to `main`:

```yaml
- run: npm install -g @mermaid-js/mermaid-cli@12
- name: Validate Mermaid diagrams
  run: ./validate_mermaid.sh
```

That job turns red if a diagram is broken, but here it does not stop the deployment. If you want it to, make the deployment depend on it.

## When it fails

The usual cause is a reserved character inside a node. Put the label in quotes, `A["API (v2)"]`, and that tends to be enough.

If `mmdc` doesn't even start in a container or in CI, what is failing is Chromium. The repository passes it `-p puppeteer-config.json` with `--no-sandbox`. Use it only to render your own diagrams in a disposable environment, because it turns off a browser protection.

The single-diagram snippets are checked against the documentation, untested; the script and the CI job are the ones in this repository.

## Where to go next

The [Mermaid page of the documentation](https://docs.frikiteam.es/en/dev/mermaid/) has the detail of the script and a few tips to keep diagrams readable.
