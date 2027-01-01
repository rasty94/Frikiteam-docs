---
title: "Fine-tuning Básico de LLMs"
description: "Introducción completa al fine-tuning de modelos de lenguaje: preparación de datos, técnicas de entrenamiento, evaluación y deployment"
tags: ['ai', 'llm', 'fine-tuning', 'performance']
difficulty: advanced
estimated_time: 11 min
category: Inteligencia Artificial
status: published
prerequisites: ["llms_fundamentals", "ollama_basics", "model_evaluation"]
updated: 2027-01-01
last_reviewed: 2026-12-27
---

# Fine-tuning Básico de LLMs

## Resumen

El fine-tuning permite adaptar modelos de lenguaje pre-entrenados a tareas específicas. Esta guía cubre el proceso completo: desde preparación de datos hasta deployment, con técnicas prácticas para optimizar rendimiento y reducir costos computacionales.

## 🎯 Por Qué Fine-tuning

### Limitaciones de los Modelos Base

```python
# Problema: Modelo genérico no entiende contexto específico
def demonstrate_limitation():
    """Muestra limitaciones de modelos sin fine-tuning."""
    
    # Modelo base responde genéricamente
    prompt = "¿Cómo configuro un servidor Nginx en Ubuntu?"
    
    # Respuesta típica de modelo base:
    # "Para configurar Nginx, instala el paquete nginx usando apt-get install nginx..."
    # Pero no conoce configuraciones específicas de empresa
    
    # Después de fine-tuning con datos de empresa:
    # "Según nuestros estándares, configura Nginx con SSL, rate limiting, 
    # y logging a Elasticsearch. Usa el template aprobado..."
```

### Beneficios del Fine-tuning

- **Adaptación a dominio:** Mejor rendimiento en tareas específicas
- **Reducción de costos:** Modelos más pequeños y eficientes
- **Control de calidad:** Respuestas consistentes con estándares
- **Privacidad:** Datos sensibles permanecen locales
- **Personalización:** Comportamiento alineado con necesidades

## 🏗️ Arquitectura del Fine-tuning

### Pipeline Completo

Un ajuste tiene siempre las mismas fases: preparar los datos, cargar el modelo base y su tokenizer, añadir el adaptador, entrenar, evaluar con ejemplos que no se han usado y guardar el resultado. Con [`SFTTrainer`](https://huggingface.co/docs/trl/sft_trainer), de TRL, casi todo se reduce a pasarle los datos, una `SFTConfig` y una `LoraConfig`: él tokeniza, aplica la plantilla de chat y el adaptador. El recorrido completo está en el [caso práctico](#ejemplo-practico-fine-tuning-para-soporte-tecnico).

## 📊 Preparación de Datos

### Estrategias de Data Collection

Es la fase que más pesa en el resultado. Reúne ejemplos reales de la tarea (preguntas con la respuesta que querrías recibir), en formato de conversación (`messages` con los roles `user` y `assistant`). Antes de entrenar, elimina duplicados y respuestas erróneas, quita secretos y datos personales, y aparta un conjunto de evaluación que el entrenamiento no vea. Los ejemplos sintéticos sirven para completar huecos, no para sustituir a los reales, y hay que revisarlos. En el [caso práctico](#ejemplo-practico-fine-tuning-para-soporte-tecnico) puedes ver el formato y la separación con `train_test_split`.

## 🎯 Técnicas de Fine-tuning

### LoRA (Low-Rank Adaptation)

LoRA congela el modelo base y entrena unas matrices pequeñas añadidas a algunas capas, así que se entrena y se guarda una fracción de los parámetros. En [`LoraConfig`](https://huggingface.co/docs/peft/package_reference/lora), `r` es el rango (más capacidad y más memoria cuanto mayor), `lora_alpha` escala el efecto del adaptador y `lora_dropout` ayuda contra el sobreajuste. En el [caso práctico](#ejemplo-practico-fine-tuning-para-soporte-tecnico) se pasa como `peft_config` al entrenador.

### Ajuste con el modelo cuantizado (QLoRA)

QLoRA aplica LoRA sobre el modelo base cargado en 4 bits, para que quepa en menos memoria de GPU. Se consigue cargando el modelo con un `BitsAndBytesConfig` (`load_in_4bit=True`) y preparándolo con `prepare_model_for_kbit_training` antes de añadir el adaptador; necesita la librería `bitsandbytes` y, en la práctica, una GPU. Los pasos están en la [guía de cuantización de PEFT](https://huggingface.co/docs/peft/developer_guides/quantization).

## 📈 Evaluación y Validación

### Framework de Evaluación

Compara el modelo base y el ajustado con las mismas preguntas del conjunto apartado. La pérdida de evaluación (la que imprime `eval_strategy="epoch"` en el [caso práctico](#ejemplo-practico-fine-tuning-para-soporte-tecnico)) sirve para detectar sobreajuste, pero no dice si las respuestas son buenas: léelas y, si la tarea tiene una salida comprobable (una categoría, un comando, un JSON), compruébala con código. Las métricas y sus límites están en [evaluación de modelos](model_evaluation.md).

## 🚀 Deployment y Producción

### Estrategias de Deployment

Hay dos caminos. Puedes servir el modelo base y cargar el adaptador encima, como hace el [caso práctico](#ejemplo-practico-fine-tuning-para-soporte-tecnico) con `PeftModel.from_pretrained` ([vLLM](vllm.md) también admite adaptadores LoRA), o fusionar ambos con `merge_and_unload()` y tratar el resultado como un modelo normal, por ejemplo para convertirlo a GGUF y usarlo con [llama.cpp](llama_cpp.md). En los dos casos, pon autenticación antes de exponerlo en la red.

## 📊 Monitoreo y Mantenimiento

### Sistema de Monitoreo

Después de desplegar, guarda una muestra de preguntas y respuestas (sin datos sensibles) y revísala. Vigila latencia y errores, y repite la evaluación con el mismo conjunto cada vez que cambies de modelo base o de adaptador. Si las preguntas reales dejan de parecerse a las de entrenamiento, toca recoger ejemplos nuevos. Lo que conviene medir está en [monitoreo de LLMs](monitoreo_llms.md).

## 🎯 Caso de Uso Completo

### Ejemplo Práctico: Fine-tuning para Soporte Técnico

Este script recorre el ciclo básico de principio a fin: prepara los datos, entrena un adaptador LoRA con [`SFTTrainer`](https://huggingface.co/docs/trl/sft_trainer) y lo carga para responder.

```bash
pip install torch transformers peft trl datasets
```

```python
from datasets import Dataset
from peft import LoraConfig, PeftModel
from transformers import AutoModelForCausalLM, AutoTokenizer
from trl import SFTConfig, SFTTrainer

BASE = "Qwen/Qwen2.5-0.5B-Instruct"
SALIDA = "soporte-lora"

# 1. Datos: pares pregunta-respuesta en formato de conversación
pares = [
    ("¿Cómo compruebo la configuración de Nginx?", "Con `sudo nginx -t`, antes de recargar."),
    ("¿Cómo recargo Nginx sin cortar conexiones?", "Con `sudo systemctl reload nginx`."),
    ("¿Cómo veo los logs de un servicio?", "Con `journalctl -u nombre.service`."),
    ("¿Cómo veo qué puertos están a la escucha?", "Con `sudo ss -tlnp`."),
    ("¿Cómo compruebo el espacio en disco?", "Con `df -h`."),
]
datos = Dataset.from_list([
    {"messages": [{"role": "user", "content": p}, {"role": "assistant", "content": r}]}
    for p, r in pares
]).train_test_split(test_size=0.2, seed=42)

# 2. Entrenar solo el adaptador LoRA
trainer = SFTTrainer(
    model=BASE,
    args=SFTConfig(
        output_dir=SALIDA,
        num_train_epochs=3,
        per_device_train_batch_size=2,
        learning_rate=2e-4,
        max_length=512,
        logging_steps=1,
        eval_strategy="epoch",
        report_to="none",
    ),
    train_dataset=datos["train"],
    eval_dataset=datos["test"],
    peft_config=LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM"),
)
trainer.train()
trainer.save_model()  # guarda el adaptador y el tokenizer en SALIDA

# 3. Cargar base + adaptador y preguntar
tokenizer = AutoTokenizer.from_pretrained(SALIDA)
modelo = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(BASE), SALIDA)
entrada = tokenizer.apply_chat_template(
    [{"role": "user", "content": "¿Cómo compruebo la configuración de Nginx?"}],
    add_generation_prompt=True,
    return_tensors="pt",
    return_dict=True,
)
salida = modelo.generate(**entrada, max_new_tokens=80, do_sample=False)
print(tokenizer.decode(salida[0][entrada["input_ids"].shape[1]:], skip_special_tokens=True))
```

Cinco ejemplos solo sirven para comprobar que el flujo funciona; el modelo no aprende nada útil con ellos. Para un caso real necesitas muchos más pares y un conjunto de evaluación que no hayas usado al entrenar (ver [evaluación de modelos](model_evaluation.md)).

## Referencias

- [Hugging Face PEFT Documentation](https://huggingface.co/docs/peft/index)
- [LoRA Paper](https://arxiv.org/abs/2106.09685)
- [Fine-tuning Best Practices](https://huggingface.co/docs/transformers/training)
- [Quantization Methods](https://huggingface.co/docs/transformers/quantization)
- [Evaluación y Testing de Modelos LLM](model_evaluation.md)
- [LLaMA.cpp: Compilación, cuantización y benchmarking](llama_cpp.md)
- [Optimización de Modelos LLM](model_optimization.md)

## 🔄 Próximos Pasos

Después del fine-tuning básico, considera explorar técnicas más avanzadas de optimización de modelos y evaluación de rendimiento.

---

*¿Has fine-tuneado algún LLM? Comparte tus experiencias y mejores prácticas en los comentarios.*