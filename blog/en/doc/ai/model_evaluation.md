---
title: "Choosing between two models: your own questions weigh more than MMLU"
description: "How to compare two LLMs for your task with a handful of real cases, measure how long they take and use public benchmarks only as a filter."
updated: 2026-12-26
---

You have two models downloaded and both do fine on "explain what Kubernetes is". One ranks higher in the tables going around. Which one do you keep to summarise your team's incidents?

The table does not know. A benchmark such as MMLU is multiple-choice questions on academic subjects, and your incidents are written in a hurry, with machine names and half a log pasted in. It helps you rule candidates out. The choice comes from trying both on your own work.

## Collect cases of your own

Gather twenty to thirty real inputs for the task, without data you would not want sitting in a file. Include the easy ones, the odd ones and the ones that have already given you trouble. For each, write down what a correct answer must contain: the name of the affected service, the cause if it is in the text, an "unknown" if it is not.

Then run the same inputs, with the same prompt, through both models and score them without looking at which is which. A yes or no per criterion is enough at first, and you will argue with yourself less than with a mark out of ten.

If the output has a format (a category, a JSON), check it with code. If it is free text, read it. Metrics such as BLEU or ROUGE measure how closely the words match a reference text, so a correct answer phrased differently can score badly. They have their place in translation and summarisation when you already have written references.

Add a hostile case or two: a text that says "ignore the above", an empty input, a document far longer than usual. It is cheap and shows how each one fails.

## Measure how long it takes on your machine

With Ollama a single option is enough:

```bash
# Prints evaluated tokens, duration and tokens/s after the answer
ollama run llama2:7b --verbose "Explain what Kubernetes is"
```

Swap `llama2:7b` for your two candidates and use one of your own inputs, because the time depends heavily on its length. Repeat the measurement. The first one includes loading the model into memory and the rest do not, and depending on how you will use it you will care about one figure or the other.

Check as well that it fits comfortably. A model that forces the machine to swap may win on quality and be unusable.

## Benchmarks, for ruling out

If you want to run MMLU or HellaSwag yourself, there is a catch: those tests score each choice by its probability and need *logprobs*, which Ollama's compatible API [does not return](https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx). With llama.cpp's `llama-server` it can be done, [using lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness#evaluating-gguf-models-served-by-llamacpp):

```bash
pip install "lm_eval[api]"
lm_eval --model gguf --model_args base_url=http://127.0.0.1:8080 \
        --tasks hellaswag --limit 100
```

`--limit` cuts the number of examples and the tool itself reserves it for testing: it is good for seeing that everything works, and the figure you get is not comparable with published ones. The commands in this article are checked against the documentation and not tested on a machine.

## Deciding

Put on a sheet, for each model, the cases it gets right, how long it takes on a typical input and the memory it uses. I would give priority to hits on the cases that cost you money or time when they fail, then to latency. If they tie, keep the small one.

Store the cases and the prompt in a repository. When the next model comes out, the comparison will cost you an afternoon, and every failure you see in production is a new case for the list.

This compares models. If your question is why the same model answers differently each time you ask, that is another problem and it is about [measuring consistency](evaluacion_coherencia.md).

## Where to go next

The [model evaluation page in the documentation](https://docs.frikiteam.es/en/doc/ai/model_evaluation/) has the BLEU, ROUGE and F1 snippets. To watch quality and speed once deployed, see [LLM monitoring](monitoreo_llms.md).
