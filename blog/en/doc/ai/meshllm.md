---
title: "Pooling the GPUs at home for a model that fits in none of them"
description: "What Mesh LLM does, how to build a mesh across your own machines without leaving it open, and when it is not worth it."
updated: 2026-12-26
---

A laptop with Apple Silicon, a desktop with an NVIDIA card, a mini PC in a cupboard. Each one loads a modest model and none can handle the one you would like to try, although adding up their memory it would work out.

[Mesh LLM](https://github.com/Mesh-LLM/mesh-llm) tries to add it up. It joins the machines into a peer-to-peer network and offers a single OpenAI-compatible API at `http://localhost:9337/v1`. If a model fits in one node, it is served there. If it fits in none, its layers are spread across several.

That split has a price. Every generated token means passing data from one machine to the next, so the network becomes part of the model. Over cable in the same house it is reasonable to try. Over Wi-Fi or across the internet, expect something slow. And if what you want fits in a single machine, use [Ollama](ollama_basics.md) and spare yourself the rest.

The project is also young and calls itself experimental. It has split its engine into a separate repository and pushed features out into plugins, so check the commands against its [documentation](https://github.com/Mesh-LLM/mesh-llm/blob/main/mesh/docs/CLI.md) before automating anything.

## Building the mesh

On each machine:

```bash
curl -fsSL https://meshllm.cloud/install.sh | bash
mesh-llm setup
```

That is a script from the internet run directly. If you would rather read it first, download it to a file and look.

On the first one, start with a model:

```bash
mesh-llm serve --model Qwen3-8B-Q4_K_M
```

It prints an invite token. On the others:

```bash
mesh-llm serve --join <token>
```

A machine that will only ask questions, without adding compute, joins with `mesh-llm client --join <token>`. And all of them see the same models at the same address:

```bash
curl -s http://localhost:9337/v1/models
```

## The token is not a password

This is where it is easy to go wrong. Not publishing the mesh sounds private, and it is not. The documentation says the token is for finding each other and connecting, and that holding it neither grants nor denies anything. Traffic is encrypted, but that does not decide who may take part. Whoever runs part of the computation sees what it processes.

For only your machines to get in, you have to turn on [admission control](https://github.com/Mesh-LLM/mesh-llm/blob/main/mesh/docs/MESHES.md#ownership-and-admission-control). Each node has an owner key:

```bash
mesh-llm auth init
mesh-llm auth status
```

With the matching identifiers, on each node you say whom you trust and that nobody else is accepted:

```bash
mesh-llm auth trust add <owner-id>
mesh-llm auth trust policy allowlist
```

Restart the nodes for the policy to take effect. Still treat the token as sensitive information.

There are two options I would leave alone while testing. `--publish` advertises your mesh so others can discover it, and `serve --auto` joins you to a public mesh. The second is a quick way to look around, knowing your prompts may end up on a stranger's computer.

## Splitting a large model

Models that get split are published in pieces on Hugging Face, so that each node downloads only its layers:

```bash
mesh-llm serve --model hf://meshllm/<repository>@<revision> --split
```

Always pin the revision. And keep in mind that the chain needs every link: the model does not serve until each node involved is ready, and if you shut down the laptop holding a slice, it is no longer complete.

If a node cannot see the others and that machine has Docker or several network interfaces, it may be advertising the wrong address. `--bind-ip` sets which one to use.

None of the above was checked on hardware for this text: it is what the project describes as of version 0.81.

## Where to go next

The [Mesh LLM page in the documentation](https://docs.frikiteam.es/en/doc/ai/meshllm/) explains the network architecture, speculative decoding and binary signatures. To place it next to single-node options, look at [local ecosystems](local_ecosystems.md).
