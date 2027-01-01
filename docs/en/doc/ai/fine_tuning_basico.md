---
title: "Basic LLM Fine-tuning"
description: "A complete introduction to fine-tuning language models: data preparation, training techniques, evaluation and deployment"
tags: ['ai', 'llm', 'fine-tuning', 'performance']
difficulty: advanced
estimated_time: 11 min
category: Artificial Intelligence
status: published
prerequisites: ["llms_fundamentals", "ollama_basics", "model_evaluation"]
updated: 2027-01-01
last_reviewed: 2026-12-27
---

# Basic LLM Fine-tuning

## Overview

Fine-tuning lets you adapt pre-trained language models to specific tasks. This guide walks through the whole process, from data preparation to deployment, with practical techniques for improving performance and cutting compute costs.

## 🎯 Why Fine-tune

### Limitations of Base Models

```python
# Problem: a generic model doesn't understand your specific context
def demonstrate_limitation():
    """Illustrates the limitations of models without fine-tuning."""
    
    # The base model answers generically
    prompt = "How do I set up an Nginx server on Ubuntu?"
    
    # Typical base model answer:
    # "To set up Nginx, install the nginx package with apt-get install nginx..."
    # But it knows nothing about company-specific configurations
    
    # After fine-tuning on company data:
    # "Per our standards, configure Nginx with SSL, rate limiting,
    # and logging to Elasticsearch. Use the approved template..."
```

### Benefits of Fine-tuning

- **Domain adaptation:** Better performance on specific tasks
- **Lower costs:** Smaller, more efficient models
- **Quality control:** Answers that stay consistent with your standards
- **Privacy:** Sensitive data never leaves your infrastructure
- **Customization:** Behaviour aligned with your actual needs

## 🏗️ Fine-tuning Architecture

### Full Pipeline

A fine-tune always has the same stages: prepare the data, load the base model and its tokenizer, add the adapter, train, evaluate on examples not used for training, and save the result. With TRL's [`SFTTrainer`](https://huggingface.co/docs/trl/sft_trainer), almost all of it comes down to passing it the data, an `SFTConfig` and a `LoraConfig`: it tokenizes, applies the chat template and the adapter. The full walk-through is in the [practical example](#practical-example-fine-tuning-for-technical-support).

## 📊 Data Preparation

### Data Collection Strategies

This is the stage that weighs most on the result. Gather real examples of the task (questions with the answer you would like to get), in conversational format (`messages` with the `user` and `assistant` roles). Before training, remove duplicates and wrong answers, strip secrets and personal data, and set aside an evaluation set that training never sees. Synthetic examples help fill gaps, not replace real ones, and they need review. The [practical example](#practical-example-fine-tuning-for-technical-support) shows the format and the split with `train_test_split`.

## 🎯 Fine-tuning Techniques

### LoRA (Low-Rank Adaptation)

LoRA freezes the base model and trains small matrices added to some layers, so only a fraction of the parameters is trained and saved. In [`LoraConfig`](https://huggingface.co/docs/peft/package_reference/lora), `r` is the rank (more capacity and more memory the higher it is), `lora_alpha` scales the adapter's effect and `lora_dropout` helps against overfitting. The [practical example](#practical-example-fine-tuning-for-technical-support) passes it to the trainer as `peft_config`.

### Fine-tuning a quantized model (QLoRA)

QLoRA applies LoRA on top of the base model loaded in 4 bits, so that it fits in less GPU memory. You get it by loading the model with a `BitsAndBytesConfig` (`load_in_4bit=True`) and preparing it with `prepare_model_for_kbit_training` before adding the adapter; it needs the `bitsandbytes` library and, in practice, a GPU. The steps are in the [PEFT quantization guide](https://huggingface.co/docs/peft/developer_guides/quantization).

## 📈 Evaluation and Validation

### Evaluation Framework

Compare the base and the fine-tuned model with the same questions from the held-out set. The evaluation loss (the one `eval_strategy="epoch"` prints in the [practical example](#practical-example-fine-tuning-for-technical-support)) helps spot overfitting, but it does not say whether the answers are good: read them and, if the task has a checkable output (a category, a command, a JSON), check it with code. Metrics and their limits are covered in [model evaluation](model_evaluation.md).

## 🚀 Deployment and Production

### Deployment Strategies

There are two paths. You can serve the base model and load the adapter on top, as the [practical example](#practical-example-fine-tuning-for-technical-support) does with `PeftModel.from_pretrained` ([vLLM](vllm.md) also supports LoRA adapters), or merge both with `merge_and_unload()` and treat the result as a regular model, for instance to convert it to GGUF and use it with [llama.cpp](llama_cpp.md). Either way, add authentication before exposing it on the network.

## 📊 Monitoring and Maintenance

### Monitoring System

After deploying, keep a sample of questions and answers (without sensitive data) and review it. Watch latency and errors, and repeat the evaluation with the same set every time you change the base model or the adapter. If real questions stop looking like the training ones, it is time to collect new examples. What to measure is covered in [LLM monitoring](monitoreo_llms.md).

## 🎯 End-to-End Use Case

### Practical Example: Fine-tuning for Technical Support

This script goes through the basic cycle end to end: it prepares the data, trains a LoRA adapter with [`SFTTrainer`](https://huggingface.co/docs/trl/sft_trainer) and loads it to answer.

```bash
pip install torch transformers peft trl datasets
```

```python
from datasets import Dataset
from peft import LoraConfig, PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer

BASE = "Qwen/Qwen2.5-0.5B-Instruct"
OUTPUT = "support-lora"

# 1. Data: question-answer pairs in conversational format
pairs = [
    ("How do I check the Nginx configuration?", "With `sudo nginx -t`, before reloading."),
    ("How do I reload Nginx without dropping connections?", "With `sudo systemctl reload nginx`."),
    ("How do I see the logs of a service?", "With `journalctl -u name.service`."),
    ("How do I see which ports are listening?", "With `sudo ss -tlnp`."),
    ("How do I check disk space?", "With `df -h`."),
]
data = Dataset.from_list([
    {"messages": [{"role": "user", "content": q}, {"role": "assistant", "content": a}]}
    for q, a in pairs
]).train_test_split(test_size=0.2, seed=42)

# 2. Train only the LoRA adapter
trainer = SFTTrainer(
    model=BASE,
    args=SFTConfig(
        output_dir=OUTPUT,
        num_train_epochs=3,
        per_device_train_batch_size=2,
        learning_rate=2e-4,
        max_length=512,
        logging_steps=1,
        eval_strategy="epoch",
        report_to="none",
    ),
    train_dataset=data["train"],
    eval_dataset=data["test"],
    peft_config=LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM"),
)
trainer.train()
trainer.save_model()  # saves the adapter and tokenizer to OUTPUT

# 3. Load base + adapter and ask
tokenizer = AutoTokenizer.from_pretrained(OUTPUT)
model_lora = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(BASE), OUTPUT)
inputs = tokenizer.apply_chat_template(
    [{"role": "user", "content": "How do I check the Nginx configuration?"}],
    add_generation_prompt=True,
    return_tensors="pt",
    return_dict=True,
)
output = model_lora.generate(**inputs, max_new_tokens=80, do_sample=False)
print(tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

Five examples only serve to check that the workflow runs; the model learns nothing useful from them. A real case needs many more pairs and an evaluation set you have not trained on (see [model evaluation](model_evaluation.md)).

## References

- [Hugging Face PEFT Documentation](https://huggingface.co/docs/peft/index)
- [LoRA Paper](https://arxiv.org/abs/2106.09685)
- [Fine-tuning Best Practices](https://huggingface.co/docs/transformers/training)
- [Quantization Methods](https://huggingface.co/docs/transformers/quantization)
- [LLM Model Evaluation and Testing](model_evaluation.md)
- [LLaMA.cpp: Compilation, quantization and benchmarking](llama_cpp.md)
- [LLM Model Optimization](model_optimization.md)

## 🔄 Next Steps

Once you're comfortable with basic fine-tuning, look into more advanced model optimization and performance evaluation techniques.

---

*Have you fine-tuned an LLM? Share your experiences and best practices in the comments.*
