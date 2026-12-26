---
title: "A language model on your own machine, called from your scripts with Ollama"
description: "Install Ollama, pull a model, pipe a log into it and call it over HTTP without leaving the API open to the whole network."
updated: 2026-12-26
---

You have a log with an error you don't understand and you'd like to ask a model about it. The trouble is that the log carries server names, users and paths you don't want to paste into a chat on the internet.

With [Ollama](https://docs.ollama.com/) the model runs on your machine and you use it like any other command. On Linux it installs with its script:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

If you don't like piping a script into `sh`, download it and read it first, or follow the [manual install](https://docs.ollama.com/linux). For macOS and Windows there is a [downloadable app](https://ollama.com/download).

## The first model

```bash
ollama pull llama3.2
ollama run llama3.2
```

The first command downloads the weights and the second opens a conversation in the terminal. [Llama 3.2](https://ollama.com/library/llama3.2) is a small model, a good way to check that everything works before pulling several gigabytes of another one. `ollama list` shows what you have downloaded and `ollama rm` deletes it.

Don't expect from a small model what you see in the big commercial ones. It summarises and explains everyday errors comfortably, but it also makes up command options with the same confidence. Read what it suggests before you run it.

## Pipe things into it

This is where it starts being useful. `ollama run` accepts text on standard input and the instruction as an argument:

```bash
journalctl -u nginx -n 50 --no-pager | ollama run llama3.2 "Explain the errors in this log"
```

Notice the `-n 50`. The model only sees what fits in its context window, which on a machine with little video memory [is 4,000 tokens by default](https://docs.ollama.com/context-length). If you dump a whole log into it, part of it is left out. Filter first with `grep` or `journalctl` and give it only the piece that matters.

## From a program

While Ollama is running it listens on port 11434, and anything that can make an HTTP request can use it:

```bash
curl http://localhost:11434/api/generate -d '{
  "model": "llama3.2",
  "prompt": "What does the command ss -tlnp do",
  "stream": false
}'
```

The text comes in the `response` field of the JSON. Without `"stream": false` the answer arrives in pieces, one object per line, which is what you want in an interface and a nuisance in a script.

If you already have code written with the OpenAI SDK there's no need to redo it: point `base_url` at `http://localhost:11434/v1/` and use any string as the key. The [compatibility layer](https://docs.ollama.com/api/openai-compatibility) covers part of the API, so check that the features you use are there.

## Before you open it to the network

By default Ollama [only listens on `127.0.0.1`](https://docs.ollama.com/faq). To use it from another computer you change that with `OLLAMA_HOST`, which on a Linux box with systemd goes in the service and not in your terminal:

```bash
sudo systemctl edit ollama.service
# Add:
# [Service]
# Environment="OLLAMA_HOST=0.0.0.0:11434"
sudo systemctl restart ollama
```

The local API asks for no password. With that change, anyone who reaches the port can use your GPU, pull models and delete them. Restrict the port in the firewall to the machines that need it, or keep it local and come in through an SSH tunnel. Never publish it on the internet as it is.

Watch out with the official Docker image too: inside the container it already listens on every interface, so whatever you publish with `-p` is just as exposed. With `-p 127.0.0.1:11434:11434` it stays on your machine.

The commands have not been tested on a machine; they were checked against the Ollama documentation.

## Where to go next

If the answers come out one word at a time, see [how to tell whether the model fits on the GPU](model_optimization.md). To give it access to your own documents there is [local RAG](rag_basics.md), and the [Ollama page in the documentation](https://docs.frikiteam.es/en/doc/ai/ollama_basics/) covers model management, Docker and Kubernetes.
