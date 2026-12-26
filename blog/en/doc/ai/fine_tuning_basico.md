---
title: "Fine-tuning with LoRA: when it is worth it and what a first run looks like"
description: "Which problems fine-tuning fixes and which it does not, how to prepare the examples and a short LoRA run with TRL and PEFT."
updated: 2026-12-26
---

You ask a model how to configure Nginx and you get the textbook answer. Your team has an agreed way of doing it, with its TLS, its limits and its log format, and the model does not know that. The first idea is usually to train it.

Stop there for a moment. Fine-tuning changes how a model answers: the format, the tone, the way it solves a kind of task. It is a poor tool for feeding it facts that change, because every change needs another training run and it cannot cite where something came from.

If what is missing is information, give it at question time with [RAG](rag_basics.md). If what fails is the format, try a prompt with examples first. Fine-tuning starts to make sense once you have done that, you have a repeated, specific task, and you can write many examples of how it should be solved.

## LoRA: training an add-on

Adjusting every weight of a model takes a lot of memory. [LoRA](https://arxiv.org/abs/2106.09685) freezes them and trains small matrices that are added on top. The result is an adapter that takes a fraction of the model's size, is stored separately and can be removed.

## The examples are the work

The script reads a `tickets.jsonl` file with one conversation per line:

```json
{"messages": [{"role": "user", "content": "The disk on db1 is at 98 %"}, {"role": "assistant", "content": "{\"category\": \"storage\", \"urgency\": \"high\"}"}]}
```

The model will copy what it sees, typos and inconsistencies included. If two identical tickets carry different urgencies, it learns that it does not matter. Remove passwords, names and addresses: a model can repeat what it has memorised. And there is no magic number of examples. Four are enough to see the script start, not to learn anything.

## The training run

Install `trl`, `peft` and `datasets` in a virtual environment and save this as `finetune.py`. It uses a [500 million parameter model](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), small on purpose so that iterating is cheap.

```python
from datasets import load_dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

data = load_dataset("json", data_files="tickets.jsonl", split="train")
splits = data.train_test_split(test_size=0.2, seed=42)

trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B-Instruct",
    train_dataset=splits["train"],
    eval_dataset=splits["test"],
    peft_config=LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM"),
    args=SFTConfig(
        output_dir="tickets-adapter",
        num_train_epochs=3,
        per_device_train_batch_size=2,
        learning_rate=2e-4,
        eval_strategy="epoch",
    ),
)
trainer.train()
trainer.save_model()
```

[`SFTTrainer`](https://huggingface.co/docs/trl/sft_trainer) applies the model's chat template to each conversation, so you do not have to make up markers such as `### Instruction:`.

The portion held out for evaluation is not used in training. Watch its loss at each epoch: if the training loss goes down and the evaluation loss goes up, the model is memorising the examples. Stop earlier or get more varied data.

## Check that it helped

The loss does not tell you whether the answer is useful. For that, load the adapter and ask something that was not in the file:

```python
from peft import AutoPeftModelForCausalLM
from transformers import AutoTokenizer

model = AutoPeftModelForCausalLM.from_pretrained("tickets-adapter")
tokenizer = AutoTokenizer.from_pretrained("tickets-adapter")

messages = [{"role": "user", "content": "The disk on db1 is at 98 %"}]
inputs = tokenizer.apply_chat_template(
    messages, add_generation_prompt=True, return_tensors="pt", return_dict=True
)
output = model.generate(**inputs, max_new_tokens=60)
print(tokenizer.decode(output[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True))
```

Do the same with the unadapted model and the same cases. If there is no noticeable difference, the fine-tune is giving you nothing and the prompt with examples is cheaper to maintain.

Both snippets were run with TRL 1.20.0 and PEFT 0.22.0 on a tiny test model, which only confirms that the code runs. Training the 500 million one and measuring quality is still to be done.

## Where to go next

The [fine-tuning page](https://docs.frikiteam.es/en/doc/ai/fine_tuning_basico/) covers quantization and deployment. To compare models methodically, see [model evaluation](model_evaluation.md).
