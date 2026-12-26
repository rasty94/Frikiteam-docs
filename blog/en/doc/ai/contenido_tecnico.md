---
title: "Release notes from your commits with a local model"
description: "From git log to a changelog draft with Ollama, without overwriting your history and with a review that catches what the model adds on its own."
updated: 2026-12-26
---

It is time to ship a release and the changelog is not written. The changes are in the commits, phrased for programmers, with their "fix typo" and their "now for real". Turning them into something a user understands is a dull job that a language model can leave half done.

Half done is the idea: it writes the draft and you sign off the release.

## The draft

With [Ollama](https://ollama.com/) installed and a model downloaded (`ollama pull gemma3`), from the root of the repository:

```bash
ultima=$(git describe --tags --abbrev=0)

{
  echo "Write release notes in English from these commits."
  echo "Group them into New, Fixes and Breaking changes."
  echo "Add nothing that is not in the list. Leave out internal changes."
  echo
  git log "$ultima"..HEAD --no-merges --pretty='- %s'
} | ollama run gemma3 > CHANGELOG.borrador.md
```

`git describe` looks for the latest tag; if the repository has none it will fail, and you will have to say by hand which commit to start from. The output goes to a separate file on purpose. Redirecting to `CHANGELOG.md` with `>` would erase everything before.

With many commits, the text may not fit in the model's context, which on machines with little GPU memory is [4,000 tokens](https://docs.ollama.com/context-length). Generate notes more often or split the list.

## The review is the job

Compare the draft with `git log` before copying anything. Look for three things: improvements nobody made ("performance has been optimised" is a classic filler), missing changes and, most serious, a breaking change tucked in among the fixes.

The model only sees each commit's subject line. If a commit says "refactor auth" and in fact forces everyone to log in again, it has no way to know. The habit of flagging it in the message fixes that, for example with the `!` from [Conventional Commits](https://www.conventionalcommits.org/en/v1.0.0/), better than a longer prompt.

## Where to stop

It is tempting to put this in the pipeline and let it commit the changelog by itself. I would not: publishing text nobody has read, with your project's name on it, goes wrong sooner or later. If you want to automate it, have the pipeline leave the draft as an artifact or open a pull request, and have someone approve it.

The same recipe works for docstrings or a first README, on the same condition. The model describes well what it has in front of it and fills in the rest with guesses, and both sound alike.

The script has not been tried with a real model; the first time, run it on a release you already published and compare with what you wrote then.

## Where to go next

The [content generation page](https://docs.frikiteam.es/en/doc/ai/contenido_tecnico/) has Python examples for docstrings, READMEs and summaries. To sharpen the instructions, [prompt engineering](prompt_engineering.md).
