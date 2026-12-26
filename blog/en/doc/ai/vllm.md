---
title: "vLLM for a whole team: context is where your memory goes"
description: "How to go from a model that answers you to one that copes with several people at once, and what to change when the GPU says it does not fit."
updated: 2026-12-26
---

You have a model running in [Ollama](ollama_basics.md), it answers well, and someone on the team asks whether they can use it too. Then someone else. By the fifth person the answers are queueing, and it feels like you are short of GPU.

Before buying another one, it helps to know what the one you have is spent on. Every conversation in flight keeps some state in video memory for each token read and written so far, called the KV cache. The model weights take the same space with one user as with a hundred. The cache grows with each of them.

[vLLM](https://docs.vllm.ai/en/stable/) is built for that trade-off. It cuts the cache into blocks that are allocated as they fill up, and it adds new requests to the batch as soon as another one finishes, without waiting for all of them. With a single request you will not notice much. The difference shows up with many at once.

## Starting it

On Linux with an NVIDIA GPU and container support installed, the easiest route is the official image:

```bash
docker run --runtime nvidia --gpus all \
  -v ~/.cache/huggingface:/root/.cache/huggingface \
  -p 127.0.0.1:8000:8000 \
  --ipc=host \
  vllm/vllm-openai:v0.36.0 \
  --model Qwen/Qwen3-0.6B
```

The volume avoids downloading the weights on every start, and `--ipc=host` gives it the shared memory it needs. The example model is tiny on purpose: first check that the GPU, the driver and the container get along, then put yours in.

What it starts speaks the OpenAI API, so your clients only change the base URL:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "Qwen/Qwen3-0.6B", "messages": [{"role": "user", "content": "Hola"}]}'
```

The port is bound to `127.0.0.1` for a reason. vLLM has `--api-key`, but it [only protects the `/v1`, `/v2`, `/inference` and `/cohere` routes](https://docs.vllm.ai/en/stable/usage/security/). Others stay open. To let the team in, put a proxy in front that only passes what is needed, or a gateway such as [LiteLLM](litellm.md), which also hands out per-person keys.

## When it says it does not fit

The first start with a real model often ends out of memory. vLLM loads the weights and reserves the rest for cache, and by default it tries to fit at least one request with the maximum context the model advertises. If it advertises 128,000 tokens, that is a lot of memory for a case that may never happen.

That is the first lever I would pull:

```bash
--max-model-len 8192
```

Set the size your requests really use, question plus answer. What is left over becomes room for more people at once.

The second is `--gpu-memory-utilization`, the fraction of the card it may take (0.92 by default). Raise it if the GPU is dedicated and lower it if it is shared. Watch out with two instances on the same card: each one computes against the total, so two at 0.9 will not coexist.

If that is still not enough, there are quantized versions of the same model, with weights in 4 or 8 bits, that take much less. Some quality is lost, so check it with your own questions. You can also compress only the cache with `--kv-cache-dtype fp8`, useful when long contexts are the problem.

One thing you no longer have to switch on is prefix caching, which reuses the work for identical beginnings. It is already on. To benefit, put what everyone shares (instructions, examples) at the start of the prompt and what changes at the end.

## And with several GPUs

`--tensor-parallel-size 4` spreads one model across four cards in the same machine. Use it when the model does not fit in one. If it does, four independent instances behind a load balancer usually do better, because they do not spend time talking to each other on every layer.

## Knowing whether you improved

Do not trust a feeling or somebody else's figures. With the server up, vLLM ships its own benchmark, which you can run inside the container with `docker exec`:

```bash
vllm bench serve \
  --model Qwen/Qwen3-0.6B \
  --dataset-name random \
  --random-input-len 1024 --random-output-len 256 \
  --num-prompts 200 --request-rate 5
```

Adjust lengths and rate to what your team will do, look at how long the first token takes and how many tokens per second come out in total, and change one parameter at a time. In production, the sign that you are falling short is in `/metrics`: `vllm:num_requests_waiting` growing and `vllm:kv_cache_usage_perc` pinned at the top.

The commands above come from the documentation and were not run on a machine for this article.

## Where to go next

The [vLLM page in the documentation](https://docs.frikiteam.es/en/doc/ai/vllm/) covers PagedAttention, quantization formats and parallelism across nodes. If you are taking it to a cluster, continue with [vLLM on Kubernetes](despliegue_kubernetes.md).
