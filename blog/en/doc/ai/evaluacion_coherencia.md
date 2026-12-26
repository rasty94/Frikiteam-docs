---
title: "Your model answers differently every time: how to measure how far to trust it"
description: "Temperature, seed and reworded questions: a simple way to measure whether an LLM says the same thing when it should."
updated: 2026-12-26
---

You ask your assistant whether a service can be restarted during office hours and it says yes. You ask again, in almost the same words, and now it advises waiting until night. Neither answer raises an error. Had you only asked the first time, you would have believed it.

Before you let a model answer other people, it pays to know how much it moves.

## Repeat the same question

The first step is the dumbest one: ask it many times and count the different answers. To be able to count them, ask for a closed answer.

```bash
for i in $(seq 20); do
  curl -s http://localhost:11434/api/generate -d '{
    "model": "llama3.1:8b",
    "prompt": "What is the default PostgreSQL port? Answer with the number only.",
    "stream": false,
    "options": {"temperature": 0.7}
  }' | jq -r '.response'
done | sort | uniq -c
```

Not tested on a machine: checked against the API documentation.

Note where `temperature` goes. In the Ollama API, model parameters go [inside `options`](https://github.com/ollama/ollama/blob/main/docs/api.md). Put it loose in the JSON and you can spend an afternoon comparing temperatures that were never applied.

Then lower the temperature to 0 and repeat. You can also set `"seed"` in `options` to try to make the output reproducible. Do not assume it will stay identical when you change the model version, the program serving it or the machine.

## Ask the same thing another way

Always repeating the same answer does not make it correct. It can be wrong with admirable consistency. So the second step is rewording: "which port does PostgreSQL listen on?", "I need to open the firewall for my Postgres, which port?". And a trick question that takes something false for granted, to see whether it corrects you or plays along.

A temperature of 0 will not save you here, because the change is in the input. If two ways of asking give incompatible answers, you have found exactly what a real user will trigger by accident.

## How to score it

With closed answers it is easy: the fraction of times the right answer comes out. Free text is harder. Comparing shared words (Jaccard similarity) is cheap and misleading: "restart the service" and "do not restart the service" share almost everything. For anything serious, read a sample, or ask for structured answers and compare the fields that matter.

There is no universal threshold. A piece of drafting can vary as much as it likes. An answer that decides whether something gets deleted should never vary, and if it does, the model cannot make that decision on its own.

## Stop it changing unannounced

Keep the questions and their accepted answers, and run them again whenever you touch something: the model, the Ollama version, the system prompt. With Ollama, `ollama list` shows the identifier of each downloaded model; note it next to the results so you know what they ran against. With an external API, request a specific model version if the provider offers one, and rerun the set now and then even if you have changed nothing.

The same method works for bias: two identical questions that differ only in the person's name or gender, and you read the differences. Counting whether the word "woman" or "man" appears says very little.

If the answers swing too much, I would try in this order: a lower temperature, a prompt that fixes the format and says what to do when it does not know, and handing it the document the fact should come from instead of relying on its memory.

## Where to go next

To compare one model with another, see [how to choose between two models](model_evaluation.md). The [consistency page in the documentation](https://docs.frikiteam.es/en/doc/ai/evaluacion_coherencia/) has a Python sketch covering stability, facts, bias and drift, to complete as you need.
