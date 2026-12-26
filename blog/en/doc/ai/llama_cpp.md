---
title: "Serving a GGUF model with llama.cpp when you want to set every knob yourself"
description: "Install llama.cpp without compiling, start llama-server with context, GPU layers and an API key, and when building it is worth the effort."
updated: 2026-12-26
---

You already have a model running locally and the questions the comfortable tool answers for you start to show up: how much context it reserves, how many layers go to the card, which exact file it is loading. Or you have a GGUF you found on Hugging Face and want to serve it as it is.

That is what [llama.cpp](https://github.com/ggml-org/llama.cpp) is for, an inference engine written in C++ that brings its own server. What you gain is control. What you lose is that the decisions are now yours. I use it with Inkling 2 Mini on a Radeon 780M, the integrated graphics of a Ryzen 7 8745HS.

## No compiling, to begin with

The reputation that you have to build it goes back a long way. Today there are [ready-made binaries](https://github.com/ggml-org/llama.cpp/releases) and [packages](https://github.com/ggml-org/llama.cpp/blob/master/docs/install.md). On macOS or Linux with Homebrew this is enough:

```bash
brew install llama.cpp
```

On Windows it is in Winget.

## Start the server

```bash
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8080
```

`-hf` downloads the model from Hugging Face and loads it. It is small on purpose, to see that everything starts. With a file of your own, replace that option with `-m path/to/model.gguf`.

Open `http://localhost:8080` and you get a chat interface, and at the same address an API that mimics OpenAI's:

```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Explain what a reverse proxy is"}]}'
```

Always set the port by hand. Recent versions [use 9931 by default](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) and earlier ones used 8080, so a script that takes it for granted can stop working after an upgrade.

## The settings I would touch

If you say nothing, llama-server takes the context length from the model itself and decides on its own how many layers go to the GPU. With models that allow huge contexts, that can ask for more memory than you have. Pinning them is the first thing:

```bash
llama-server -m model.gguf -c 8192 -ngl all --port 8080
```

`-c` is the context in tokens. `-ngl` is the layers on the card: `all` puts them all there, `auto` is the default and a specific number is for splitting when it doesn't fit. If loading fails, lower the context before the layers, because whatever stays on the CPU slows down every answer.

## Sharing it on the network

The server only listens on `127.0.0.1`. For other computers to reach it, it needs `--host 0.0.0.0`, and at that point give it a key, because by default it has none:

```bash
export LLAMA_API_KEY="$(openssl rand -hex 32)"
echo "$LLAMA_API_KEY"
llama-server -m model.gguf -c 8192 --host 0.0.0.0 --port 8080
```

Clients send it in the `Authorization: Bearer` header. The key travels unencrypted as long as there is no TLS in front, so outside your own network put it behind a reverse proxy with HTTPS.

## When to compile

When the available binary doesn't make use of your hardware or you need a backend it doesn't include. The two usual cases are NVIDIA with CUDA and AMD or Intel with Vulkan:

```bash
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
cmake -B build -DGGML_CUDA=ON        # or -DGGML_VULKAN=ON
cmake --build build --config Release -j
```

You need the CUDA Toolkit or the Vulkan SDK beforehand, and the binaries end up in `build/bin/`. The [build guide](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) details each backend. On a Mac with Apple Silicon no option is needed: Metal comes enabled.

If you don't feel like deciding any of this, stay with [Ollama](ollama_basics.md). There is no merit in wrestling with the settings of a model that was already working for you.

The project moves fast: if an option doesn't exist in your version, look at `llama-server --help`.

## Where to go next

Quantization and speed measurement are in [how to tell whether a model fits on the GPU](model_optimization.md). All the backends, the CLI and `llama-bench` are on the [llama.cpp page in the documentation](https://docs.frikiteam.es/en/doc/ai/llama_cpp/).
