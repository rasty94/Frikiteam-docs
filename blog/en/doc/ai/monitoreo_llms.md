---
title: "Your inference server is slow: queue, long prompt or full cache"
description: "What to watch in a production LLM with vLLM metrics: time to first token, queue, KV cache and truncated answers."
updated: 2026-12-26
---

You have Prometheus, you point the scrape at the inference server, import an HTTP panel and read "p95 latency: 47 seconds". You cannot tell whether anything is wrong. A 1,500-token answer takes longer than a 50-token one even if the server is just as fast, so total duration mostly tells you how much text was generated.

To know where the time goes you have to split the request in two. First the model processes the whole prompt in one go (prefill). Then it generates the answer token by token (decode). Time to first token, TTFT, includes the wait in the queue and the prefill, and it is what the user experiences as "it is not answering". Time per subsequent token, TPOT, is the speed at which they see text appear.

## The metrics are already there

vLLM publishes metrics at `/metrics`, on the same port as the API. Before writing any query, look at what your version exposes, because names have changed between versions and a panel asking for a metric that does not exist draws a gap without any error.

```bash
curl -s http://localhost:8000/metrics | grep '^# HELP vllm:'
```

The names below are checked against the [vLLM code](https://github.com/vllm-project/vllm/blob/main/vllm/v1/metrics/loggers.py); the queries have not been tested on a server. Start with TTFT:

```promql
histogram_quantile(
  0.95,
  sum(rate(vllm:time_to_first_token_seconds_bucket[5m])) by (le, model_name)
)
```

## If TTFT goes up, look at the queue

```promql
vllm:num_requests_waiting
vllm:kv_cache_usage_perc
sum(rate(vllm:num_preemptions_total[5m])) by (model_name)
```

If requests are waiting, you lack capacity. If the queue is empty and TTFT rises anyway, the most likely cause is longer prompts coming in, common when a RAG starts stuffing in too many chunks.

The KV cache is the memory taken by the context of each active request. When it fills up, vLLM keeps requests waiting or evicts a running one to recompute it later: those are *preemptions*. A cache at 90% can be a well-used machine. Sustained evictions mean you are already past the limit.

Do not go by the GPU utilisation from `nvidia-smi`. It says some kernel is running, without saying how much of the chip is busy.

## The failure that raises no error

When an answer hits the `max_tokens` limit, it is cut mid-sentence, or leaves a JSON unclosed, and returns a 200. No HTTP error panel notices.

```promql
sum(rate(vllm:request_success_total{finished_reason="length"}[15m]))
  / sum(rate(vllm:request_success_total[15m]))
```

This is the panel I would add on day one, next to TTFT and the queue.

## What to alert on

Few alerts, each with something to do when it arrives: the server is not responding, there is a queue for several minutes, there are evictions or TTFT has been degraded for a while. Thresholds come from your normal traffic, so watch for a few days before fixing them. An alert on GPU at 100% or on total latency will fire every time someone asks for a long summary.

## With Ollama

Ollama has no Prometheus `/metrics`. It does return [timings and token counts](https://github.com/ollama/ollama/blob/main/docs/api.md) with each response, in nanoseconds: `eval_count` divided by `eval_duration` gives you tokens per second, and `load_duration` gives away cold loads. To get a histogram you have to wrap the calls in a small exporter; the documentation includes one. If what you need is to manage queues and concurrency, the decision is already to change engines.

A warning if you also want to keep prompts to review quality: people type names, addresses and passwords into a chat. Redact personal data before writing to disk, sample instead of keeping everything and delete early.

## Where to go next

The [monitoring page in the documentation](https://docs.frikiteam.es/en/doc/ai/monitoreo_llms/) has the rest of the dashboard, the alert rules, the cost-per-token calculation and sampling with redaction. Setting up Prometheus and Grafana is covered in the [observability stack](../monitoring/observability_stack.md).
