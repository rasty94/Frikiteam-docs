---
title: "Your local model is slow: how to tell whether it fits on the GPU"
description: "How to see whether Ollama is using the CPU, how much a model really takes and what to adjust: quantization, context and KV cache."
updated: 2026-12-26
---

You download a model, ask it the first question and the words come out one at a time. The GPU barely warms up and the CPU is flat out. It nearly always means the same thing: the model doesn't fit entirely in the card's memory.

You can check in a second, right after using the model:

```bash
ollama ps
```

The `PROCESSOR` column tells you. With `100% GPU` it's all inside. Something like `48%/52% CPU/GPU` [means it has been split](https://docs.ollama.com/faq) between the card and RAM, and the part running on the CPU sets the pace.

## How much it really takes

A model's weight comes from multiplying its parameters by the bits each one is stored in. Quantizing means storing them in fewer bits. An example with the sizes Ollama publishes for [Qwen3 8B](https://ollama.com/library/qwen3/tags): 16 GB in FP16, 8.9 GB in Q8 and 5.2 GB in Q4_K_M.

What you may not know is that you're already using a quantized model. `ollama pull qwen3:8b` downloads the Q4_K_M version. The others are requested with the full tag, such as `qwen3:8b-q8_0`.

My starting point would be Q4_K_M. Going up to Q8 makes sense if you have memory to spare and notice the difference in your tests; FP16 to serve a model at home almost never. And rather than a large, heavily cut-down model, I'd try a somewhat smaller one in Q4, comparing both with the questions you're actually going to ask. No "quality retained" table applies to your case.

## Context takes room too

On top of the weights comes the KV cache, which holds what has already been processed of the conversation. It grows with the context, and it's why a model that fitted stops fitting when you widen the window.

Ollama picks [the default window based on VRAM](https://docs.ollama.com/context-length): 4k below 24 GiB, 32k between 24 and 48, and 256k from there up. If 4k is too short for you (you'll notice it forgets the start of a long document), raise it, knowing you pay for it in memory.

You can trim that bill by storing the cache with less precision:

```bash
OLLAMA_CONTEXT_LENGTH=8192 OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve
```

According to Ollama's documentation, `q8_0` uses roughly half the memory of the default with a very small loss, and it needs Flash Attention, which Ollama enables by itself when the hardware supports it. The variable affects every model that process serves. If you run Ollama as a systemd service, the variables go in the unit, not in your terminal.

## If the model isn't in the library

For a model from Hugging Face or one you fine-tuned, quantization is done with [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/master/tools/quantize): convert to GGUF in FP16, then reduce. Ollama doesn't quantize a GGUF on import, so this step comes first.

```bash
./build/bin/llama-quantize model-f16.gguf model-Q4_K_M.gguf Q4_K_M

# Measure speed on your machine
./build/bin/llama-bench -m model-Q4_K_M.gguf -p 512 -n 128
```

Plenty of old guides mention `convert.py` and `./quantize`; those are no longer the current names.

Pruning and distillation also shrink models, but they involve training. To run an existing one at home you don't need them: choose size, quantization and context, in that order, and look at `ollama ps` after each change.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Keep going

- [Model optimization in the docs](https://docs.frikiteam.es/en/doc/ai/model_optimization/), with the techniques left out here and vLLM to serve several users
- [Local chatbots](chatbots_locales.md), to give it an interface
