---
title: "Trying local models without opening a terminal, with LM Studio"
description: "Pick a model that fits your computer, compare it with your own questions and connect it to your code through LM Studio's local API."
updated: 2026-12-26
---

You want to know whether a local model is any use to you before setting anything up. You're not after a service or a container: you want to download one, ask it three questions of your own and, if it doesn't convince you, try another.

[LM Studio](https://lmstudio.ai/) is built for that. It is a desktop application for Windows, macOS and Linux, free [for use at work too](https://lmstudio.ai/blog/free-for-work), although the application itself is not open source.

Before installing it, check the [requirements](https://lmstudio.ai/docs/app/system-requirements). On a Mac it needs Apple Silicon and macOS 14 or later; Intel Macs are left out. On an x86 Windows PC the CPU has to support AVX2, and on Linux it ships as an AppImage and asks for Ubuntu 20.04 or newer. 16 GB of RAM is recommended.

## Choosing what to download

In the **Discover** tab you search for a model by name and its variants show up, with different quantization levels. The lower the number, the less it takes and the more quality is trimmed. If you don't know where to start, take the Q4_K_M variant of a model your computer can load comfortably.

The application tells you whether it fits entirely on the GPU, only partly, or is probably too large. Trust that label to rule models out. A model split between the card and RAM works, but quite a bit more slowly. On a Mac you'll also see MLX versions, prepared for Apple Silicon.

## Load and compare

In the **Chat** tab you pick the model in the selector at the top and it is loaded into memory. Before loading it you can touch two settings that matter: context length, which is how much conversation or document it remembers, and *GPU offload*, how many layers go to the card. Both cost memory. If loading fails, lower the context first.

To compare two models, use the same questions and make them about your work: a real error you already know how to solve, a script you can review, a text you have to summarise. A riddle from the internet tells you nothing about whether it will help you on Monday.

## Connect it to your code

Once one convinces you, the [local server](https://lmstudio.ai/docs/developer/core/server) is switched on in the **Developer** tab. It listens on port 1234 and mimics the OpenAI API. First ask which models it has, because requests need the exact name:

```bash
curl http://localhost:1234/v1/models
```

With that identifier, any program that uses the OpenAI SDK works by changing the address:

```python
from openai import OpenAI

# The key is a placeholder as long as you don't enable authentication
client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
model = client.models.list().data[0].id

response = client.chat.completions.create(
    model=model,
    messages=[{"role": "user", "content": "Explain what a Kubernetes Deployment is"}],
)
print(response.choices[0].message.content)
```

You can do the same from the terminal with `lms`, which [comes with the application](https://lmstudio.ai/docs/cli): `lms server start` starts the server and `lms ps` says what is loaded.

You can offer that server to the rest of your network with the *Serve on Local Network* option or with [`lms server start --bind 0.0.0.0`](https://lmstudio.ai/docs/developer/core/server/serve-on-network). By default it asks for no credentials, so enable [API tokens](https://lmstudio.ai/docs/developer/core/authentication) in the server settings first.

The Python example is untested: it relies on the LM Studio documentation.

## When I wouldn't use it

For something that has to be always on in a server with no screen, my first choice would be Ollama or llama.cpp. LM Studio has a mode without an interface, [llmster](https://lmstudio.ai/docs/developer/core/headless), but if your starting point is automation, the window that makes this application comfortable adds nothing for you.

## Where to go next

If you already know the terminal is your thing, start with [Ollama](ollama_basics.md). The load and sampling parameters and the full CLI are on the [LM Studio page in the documentation](https://docs.frikiteam.es/en/doc/ai/lm_studio/).
