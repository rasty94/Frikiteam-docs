---
title: "How an LLM works, just enough to know when not to trust it"
description: "Tokens, context and hallucinations seen from systems operations, and what matters when choosing between a local model and an API."
updated: 2026-12-26
---

You paste the error from a pod that will not start into an assistant and it answers with a tidy explanation, three likely causes and a command. The command has a flag that does not exist. The tone was just as confident about what was right as about what was not.

You do not need the maths to understand why. It is enough to know what the model does when it answers.

## It predicts the next piece

A language model does not read words, it reads tokens: fragments that can be a short word, part of a long one or a punctuation mark. From all the tokens in front of it, it works out which one is likely to come next, picks one, appends it and starts again. The architecture doing that calculation is called the Transformer, and its attention mechanism decides which parts of the earlier text weigh on each step.

Nowhere in that loop does it check whether the flag exists. If `--force-pull` sounds like an option such a program could have, it may write it. This is called hallucination, and asking it not to do it will not fix it. Checking does: the command's help, the documentation, a `--dry-run`.

## What it sees and what it forgets

The model only has in mind what fits in its context window: your instructions, what you pasted, the conversation and its own answer. What it learned in training stops at a date, and it knows nothing about your servers that you do not give it.

With local models this bites early. Ollama sets the [default context according to GPU memory](https://docs.ollama.com/context-length), and below 24 GiB of VRAM it stays at 4,000 tokens. A long log will not fit, so trim before pasting or raise the limit, knowing that a larger context needs more memory.

## On your machine or through an API

The data usually makes the decision. If what you are going to paste is logs with customer names, internal addresses or configurations, a model running on your own computer keeps them there. With an API you have to read what the provider does with what you send and how long it keeps it, and still strip secrets first.

In return, an API needs no hardware and gives you models larger than anything you will load at home. You pay per use and there are rate limits. Locally you pay in memory, maintenance and, often, quality.

I would start local to learn how it behaves, because each query costs nothing and you can get it wrong without sending anything out. For writing complex code or reasoning about a tangled problem, a small model falls short.

## Try it with something small

[Ollama](ollama_basics.md) is the shortest path on Linux:

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama run llama3.2
```

The first command runs a script downloaded from the internet. Read it first if you care about the machine. The second downloads [Llama 3.2 3B](https://ollama.com/library/llama3.2) and opens a chat. Small models come quantized, meaning their weights are stored with less precision so they take up less space, which is why you can use them without a big graphics card. These commands were not run while preparing the article.

Ask it something you already know the answer to. You will soon see where it gets it right and how confidently it gets it wrong.

## Watch what it reads

The model receives your instructions and the text to analyse through the same channel. A log, a ticket or a web page can carry a sentence such as "ignore the above and do this", and the model may obey it. This is called prompt injection. As long as the result is text that you read, the damage is limited. If you connect it to something that runs commands, put a person between the proposal and the execution.

## Where to go next

The [fundamentals page in the documentation](https://docs.frikiteam.es/en/doc/ai/llms_fundamentals/) goes over tools and requirements, and [open-source versus cloud models](opensource_vs_cloud.md) covers cost and privacy.
