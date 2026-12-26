---
title: "Local model or API? Do the maths and decide what goes where"
description: "The break-even point between your hardware and a paid API, which data cannot leave your network and what to do when the server does not answer."
updated: 2026-12-26
---

The month's API bill arrives and someone says that money would buy a GPU. Someone else replies that the local model is free but dim. Both skip the maths, and both frame as a choice what is nearly always a split.

## The maths

Local is not free. You pay for the hardware over time, the electricity and the hours spent looking after it. Divide that by the tokens you actually generate:

```text
fixed_cost_month = hardware_price / lifetime_months + kWh_month × kWh_price + maintenance_hours × your_hourly_rate

breakeven_tokens_month = fixed_cost_month / API_price_per_million × 1,000,000
```

With made-up assumptions, only to show how the sum works: a 3,000 machine written off over 36 months, 14 of power and 100 of maintenance add up to about 197 a month. At 2 million tokens, each million costs you almost 99. At 500 million, about 0.39. Same machine.

Put in your own numbers and your provider's rate, checked on the day you do the sum. Input and output prices usually differ, so use the weighted average of your traffic. If you are far below break-even, running your own inference is a hobby (a perfectly respectable one).

## What the maths does not measure

Privacy can decide before price does. With an API, the whole prompt leaves your network along with everything you put in it: history, document chunks, logs. If there is personal data in there you need a legal basis and a data processing agreement; if it belongs to a customer, the contract may forbid passing it on. And it rarely comes in a field labelled "ID number": it comes pasted inside a ticket. A server of your own that you call over `http://` across a shared network is not private either.

Quality counts too. For classifying, extracting fields, rewriting paragraphs or generating *embeddings*, a small open model is usually enough. For multi-step reasoning or code with many constraints, the large paid models are still ahead.

Before writing off the local one, try slicing the task up. This repository used to publish to WordPress with a script that asked an LLM to improve the style. When a small local model was asked to rewrite the entire document while keeping its structure, it failed 100% of the time, even with the structure hidden behind markers. Limited to rewriting the introduction, which is where the tone lives and there is nothing to break, things changed.

Hardware sets the ceiling. On a laptop with 18 GB of unified memory, the system and applications take one share and the context another, so about 10 GB of model is comfortable. Go past it and the machine starts swapping and stops being usable.

## What happens when it does not answer

That script had a chain of servers by priority: a powerful remote vLLM, a more modest remote Ollama and, last, your own machine. Before falling back to the last one it asked (the script printed in Spanish):

```text
  Aviso: http://tu-servidor:8000/v1 no responde.
  ¿Ejecutar en local? (S/n):
```

That is, "server not responding, run locally?". The idea still holds. Jumping from one server to another can be automatic. When the next destination is the laptop of whoever ran the command, it takes their memory, their battery and several minutes of their time, so they get to decide. With no terminal there is nobody to ask, and then it does not run locally. And if nothing is left, the main task goes on: the document was published without rewriting, because the polish was optional.

The dangerous version of such a chain is the one that, with your own server down, sends sensitive data to an external API without telling you. For that content, the last resort is to fail.

## The split

I would write it into configuration like this: anything with personal or customer data goes only to models you run; so does simple, repetitive volume; the hard work with no sensitive data goes to an API. The model name, in an environment variable. And a set of your own test cases for the day the provider retires the one you use, which will happen.

The formula and the split rule are a starting point, with no performance measurements behind them.

## Where to go next

To build the test set, see [how to choose between two models](model_evaluation.md). The fallback chain code and the checklist are on the [full documentation page](https://docs.frikiteam.es/en/doc/ai/opensource_vs_cloud/), and [LiteLLM](litellm.md) gives you ready-made routing when two destinations fall short.
