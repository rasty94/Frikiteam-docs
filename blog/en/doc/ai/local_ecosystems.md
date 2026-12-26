---
title: "Ollama, LM Studio, llama.cpp or vLLM: which one to install for a local model"
description: "Four tools that overlap and one question that separates them: who is going to use the model and from where."
updated: 2026-12-26
---

You want to run a model on your machine, you look up how and four names come up. Comparisons put them in the same table, as if they were four brands of the same thing, and that's not what they are.

The question that saves time is who is going to use that model.

## If it's you, from a window

[LM Studio](lm_studio.md). You search for models, download them and chat without typing a command, and the application warns you if a model is too large for your computer. It works very well for what almost everyone needs at first, which is finding out whether a local model is useful to them. The application is not open source; if that matters to you, move on to the next one.

## If it's a script, an editor or a service of yours

[Ollama](ollama_basics.md). It is driven from the terminal, pulls models by name and leaves an API running that you point your programs at. It is the one I would install if I had no reason to pick another.

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama run llama3.2
```

The script is the Linux one; for macOS and Windows you [download the application](https://ollama.com/download). They have not been tested here.

## If you want to decide the settings

[llama.cpp](llama_cpp.md). You choose the GGUF file, the context, how many layers go to the GPU and, if needed, which backend you build it with. Compiling is not mandatory: there are [packages and binaries](https://github.com/ggml-org/llama.cpp/blob/master/docs/install.md). It makes sense with unusual or tight hardware, or when you already know what you want to change and the tool on top won't let you.

LM Studio uses llama.cpp for GGUF models, so moving from one to the other mostly changes how much you decide.

## If many people are going to use it at once

This is where [vLLM](https://docs.vllm.ai/) comes in, and it is meant for something else: serving many simultaneous requests while making the most of one or several server GPUs. It takes more work to set up and, according to its [requirements](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/), it runs on Linux, not natively on Windows. For one person on a laptop it is extra complication with nothing to gain.

## What doesn't change with your choice

All four can expose an OpenAI-style API. If you write your code against it and keep the address and model name in configuration, switching tools later is cheap. That's why I wouldn't overthink it: start with the one that fits today.

Memory doesn't change either. None of them makes room for a model that doesn't fit, and all of them are slow when part of it ends up on the CPU. Before blaming the tool, check [whether the model fits on the GPU](model_optimization.md).

And with all of them, opening that API to the network is a separate decision. Check whether it asks for a key before changing the address it listens on, because out of the box it usually doesn't.

## Where to go next

If what you want is to spread a model across several machines, look at [MeshLLM](meshllm.md). The comparison table is on the [ecosystems page in the documentation](https://docs.frikiteam.es/en/doc/ai/local_ecosystems/).
