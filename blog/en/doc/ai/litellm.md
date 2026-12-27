---
title: "One key per team for all your models, with a budget"
description: "Putting LiteLLM in front of your AI providers to know who spends what, revoke access and stop handing out the real keys."
updated: 2026-12-26
---

You start with one provider key in a `.env`. A few months later it is in three repositories, on the laptop of someone who was trying things out, and in a script nobody remembers. The bill arrives, it has gone up, and there is no way to tell whose money is whose. Rotating the key would break everything at once.

[LiteLLM](https://docs.litellm.ai/) solves this by sitting in the middle. It is a proxy that speaks the OpenAI API towards your applications and each provider's API behind it. Only the proxy holds the real keys. Each team gets its own, with the models it may use and a spending cap. I use it mainly for load balancing, routing between models and guardrails.

If you are one person with one script, you do not need it. It starts to pay off when there is more than one consumer.

## The configuration

The `config.yaml` file translates the names your applications ask for into concrete models:

```yaml
model_list:
  - model_name: nube
    litellm_params:
      model: anthropic/claude-sonnet-5
      api_key: os.environ/ANTHROPIC_API_KEY

  - model_name: local
    litellm_params:
      model: ollama/llama3
      api_base: http://ollama:11434

general_settings:
  master_key: os.environ/LITELLM_MASTER_KEY
  database_url: os.environ/DATABASE_URL
```

Your code asks for `nube` (the cloud one) or `local`. The day you change provider, you change two lines here and the applications do not notice.

The `master_key` is the admin key: with it you create keys and change budgets. Do not write it in the file or give it to any application. And the database, a Postgres, is not optional for what we want, because without it there are no per-team keys and no spending history.

## Before starting it: the version

This proxy keeps all your keys together, which makes it a tempting target. On 18 December 2026 [several security advisories](https://github.com/BerriAI/litellm/security/advisories) were published, two of them critical: one let an attacker take over the admin role with no key at all. Use 1.114.1 or later. In March, two PyPI releases (1.82.7 and 1.82.8) also [shipped compromised](https://docs.litellm.ai/blog/security-update-march-2026).

Pin the image tag instead of using `latest`, and subscribe to the repository's advisories.

```bash
docker run --rm -p 127.0.0.1:4000:4000 \
  -e LITELLM_MASTER_KEY -e DATABASE_URL -e ANTHROPIC_API_KEY \
  -v "$(pwd)/config.yaml:/app/config.yaml" \
  docker.litellm.ai/berriai/litellm:v1.115.1 \
  --config /app/config.yaml
```

The `master_key` has to start with `sk-`. Generate a long random one.

## A team's key

```bash
curl -X POST http://localhost:4000/key/generate \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"models": ["nube", "local"], "max_budget": 50, "duration": "30d", "key_alias": "datos"}'
```

The response brings a key that works like an OpenAI one, pointed at your proxy. It can call those two models, expires after 30 days and is blocked on reaching 50 dollars. If it leaks, you revoke it without touching the provider's.

One detail causes confusion. Spend is computed from a price-per-token table, and a model on Ollama is listed at zero cost: it can be used without limit and the budget will not move. If you want it to count, give it [a price of your own](https://docs.litellm.ai/docs/proxy/custom_pricing).

## If a provider goes down

With two models declared, the proxy can move to the second once the first runs out of retries:

```yaml
router_settings:
  num_retries: 2
  fallbacks: [{"nube": ["local"]}]
```

It is convenient and has small print: a small local model does not answer like a large paid one. Turn it on where a worse answer beats none, and not on tasks where someone will trust the result without looking.

When you take it to production with several replicas you will also need Redis, so that all of them count the same spend and the same limits. And bear in mind that every call now goes through a single piece: if it falls, everything behind it falls too.

The configuration is taken from the official documentation, with no trial run in a real environment.

## Where to go next

The [LiteLLM page in the documentation](https://docs.frikiteam.es/en/doc/ai/litellm/) covers load balancing, caching, metrics and Kubernetes deployment. If your local model falls short for several people, look at [vLLM](vllm.md).
