---
title: "Fine-tuning con LoRA: cuándo merece la pena y cómo es un primer ajuste"
description: "Qué problemas arregla el fine-tuning y cuáles no, cómo preparar los ejemplos y un ajuste LoRA corto con TRL y PEFT."
updated: 2026-12-26
---

Le preguntas a un modelo cómo se configura Nginx y te da la respuesta de manual. En tu equipo hay una forma acordada de hacerlo, con su TLS, sus límites y su formato de logs, y eso no lo sabe. La primera idea suele ser entrenarlo.

Conviene frenar ahí. El fine-tuning cambia cómo responde un modelo: el formato, el tono, la manera de resolver un tipo de tarea. Es mala herramienta para meterle datos que cambian, porque cada cambio pide otro entrenamiento y no hay forma de que cite de dónde sacó algo.

Si lo que falta es información, dásela en el momento con [RAG](rag_basics.md). Si lo que falla es el formato, prueba antes un prompt con ejemplos. El fine-tuning empieza a tener sentido cuando ya has hecho eso, tienes una tarea repetida y concreta, y puedes escribir muchos ejemplos de cómo debe resolverse.

## LoRA: entrenar un añadido

Ajustar todos los pesos de un modelo pide mucha memoria. [LoRA](https://arxiv.org/abs/2106.09685) los congela y entrena unas matrices pequeñas que se suman a ellos. El resultado es un adaptador que ocupa una fracción del modelo, se guarda aparte y se puede quitar.

## Los ejemplos son el trabajo

El script lee un fichero `tickets.jsonl` con una conversación por línea:

```json
{"messages": [{"role": "user", "content": "El disco de db1 está al 98 %"}, {"role": "assistant", "content": "{\"categoria\": \"almacenamiento\", \"urgencia\": \"alta\"}"}]}
```

El modelo copiará lo que vea, también las erratas y las incoherencias. Si dos tickets iguales llevan urgencias distintas, aprende que da igual. Quita contraseñas, nombres y direcciones: un modelo puede repetir lo que ha memorizado. Y no hay un número mágico de ejemplos. Cuatro sirven para ver que el script arranca, no para aprender nada.

## El ajuste

Instala `trl`, `peft` y `datasets` en un entorno virtual y guarda esto como `ajuste.py`. Usa un [modelo de 500 millones de parámetros](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct), pequeño a propósito para que iterar sea barato.

```python
from datasets import load_dataset
from peft import LoraConfig
from trl import SFTConfig, SFTTrainer

datos = load_dataset("json", data_files="tickets.jsonl", split="train")
partes = datos.train_test_split(test_size=0.2, seed=42)

trainer = SFTTrainer(
    model="Qwen/Qwen2.5-0.5B-Instruct",
    train_dataset=partes["train"],
    eval_dataset=partes["test"],
    peft_config=LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM"),
    args=SFTConfig(
        output_dir="adaptador-tickets",
        num_train_epochs=3,
        per_device_train_batch_size=2,
        learning_rate=2e-4,
        eval_strategy="epoch",
    ),
)
trainer.train()
trainer.save_model()
```

[`SFTTrainer`](https://huggingface.co/docs/trl/sft_trainer) aplica la plantilla de chat del modelo a cada conversación, así que no tienes que inventarte marcas como `### Instruction:`.

La parte reservada para evaluar no entra en el entrenamiento. Mira su pérdida en cada época: si la de entrenamiento baja y la de evaluación sube, el modelo se está aprendiendo los ejemplos de memoria. Para antes o consigue más datos variados.

## Comprueba que ha servido

La pérdida no te dice si la respuesta es útil. Para eso, carga el adaptador y pregúntale algo que no estuviera en el fichero:

```python
from peft import AutoPeftModelForCausalLM
from transformers import AutoTokenizer

modelo = AutoPeftModelForCausalLM.from_pretrained("adaptador-tickets")
tokenizer = AutoTokenizer.from_pretrained("adaptador-tickets")

mensajes = [{"role": "user", "content": "El disco de db1 está al 98 %"}]
entrada = tokenizer.apply_chat_template(
    mensajes, add_generation_prompt=True, return_tensors="pt", return_dict=True
)
salida = modelo.generate(**entrada, max_new_tokens=60)
print(tokenizer.decode(salida[0][entrada["input_ids"].shape[1]:], skip_special_tokens=True))
```

Haz lo mismo con el modelo sin adaptar y con los mismos casos. Si no hay una diferencia que se note, el ajuste no te está dando nada y el prompt con ejemplos sale más barato de mantener.

Los dos fragmentos se han ejecutado con TRL 1.20.0 y PEFT 0.22.0 sobre un modelo de prueba diminuto, que solo confirma que el código corre. Falta entrenar el de 500 millones y medir la calidad.

## Para seguir

La [página de fine-tuning](https://docs.frikiteam.es/doc/ai/fine_tuning_basico/) entra en cuantización y despliegue. Para comparar modelos con método, [evaluación de modelos](model_evaluation.md).
