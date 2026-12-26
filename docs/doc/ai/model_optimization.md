---
title: "Optimización de Modelos LLM"
description: "Técnicas de optimización para ejecutar LLMs en hardware limitado: cuantización, pruning, distilación y estrategias de deployment"
tags: ['ai', 'llm', 'performance', 'quantization']
difficulty: intermediate
estimated_time: 7 min
category: Inteligencia Artificial
status: published
prerequisites: ["llms_fundamentals", "ollama_basics"]
updated: 2026-12-26
last_reviewed: 2026-12-26
---

# Optimización de Modelos LLM

## Resumen

La optimización de modelos LLM es crucial para ejecutar modelos grandes en hardware limitado. Esta guía cubre técnicas como cuantización, pruning, distilación y estrategias de deployment que permiten reducir el uso de memoria y mejorar el rendimiento sin sacrificar significativamente la calidad.

## 🎯 Por Qué Optimizar Modelos LLM

### Problemas Comunes sin Optimización

- **Memoria insuficiente:** Modelos de 7B-70B parámetros requieren 14-140GB+ de RAM/VRAM
- **Velocidad lenta:** Inferencia puede tomar segundos por token
- **Costos elevados:** Hardware GPU caro para deployment
- **Escalabilidad limitada:** Dificultad para servir múltiples usuarios

### Beneficios de la Optimización

- ✅ **Alrededor de un tercio de la memoria** de FP16 con cuantización de 4 bits
- ✅ **Hardware más accesible:** GPUs de gama media o CPUs
- ✅ **Mayor throughput:** Más usuarios simultáneos
- ✅ **Costos reducidos:** Menos hardware necesario

## 🔢 Cuantización (Quantization)

### ¿Qué es la Cuantización?

La cuantización reduce la precisión de los pesos del modelo de float32 (4 bytes) a formatos más pequeños como float16, int8 o int4, manteniendo la funcionalidad.

### Tipos de Cuantización

#### 1. **Post-Training Quantization (PTQ)**
- Se aplica después del entrenamiento
- No requiere re-entrenamiento
- Rápida y sencilla de implementar

```bash
# La etiqueta indica la cuantización
ollama pull qwen3:8b-fp16     # 16 GB
ollama pull qwen3:8b-q4_K_M   # 5.2 GB
```

#### 2. **Quantization-Aware Training (QAT)**
- Se entrena considerando la cuantización
- Mejor precisión pero más complejo
- Usado en producción crítica

### Niveles de Cuantización

| Precisión | Memoria | Uso |
|-----------|---------|-----|
| FP32 | 100% | Entrenamiento |
| FP16 | 50% | GPUs modernas |
| INT8 | 25% | GPUs, CPUs |
| INT4 | 12.5% | CPUs, edge |

### Implementación Práctica

#### Con Ollama (GGUF)

```bash
# Ollama no cuantiza un GGUF al importarlo: se cuantiza antes con llama.cpp
echo "FROM ./model-Q4_K_M.gguf" > Modelfile
ollama create my-model -f Modelfile
```

#### Con llama.cpp

```bash
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
pip install -r requirements.txt
cmake -B build && cmake --build build --config Release

# Convertir un modelo de Hugging Face a GGUF
python convert_hf_to_gguf.py /path/to/model --outfile model-f16.gguf --outtype f16

# Cuantizar
./build/bin/llama-quantize model-f16.gguf model-Q4_K_M.gguf Q4_K_M
```

## 🌿 Pruning (Poda)

### Concepto Básico

El pruning elimina conexiones neuronales poco importantes, reduciendo el tamaño del modelo sin afectar significativamente el rendimiento.

### Técnicas de Pruning

#### 1. **Weight Pruning**
- Elimina pesos individuales por debajo de un threshold
- Efectivo pero requiere fine-tuning posterior

#### 2. **Structured Pruning**
- Elimina neuronas, capas o atención heads completas
- Más eficiente para hardware
- Ejemplos: eliminar 20-30% de atención heads

#### 3. **Caché KV y prefijos comunes**

La caché KV guarda lo ya calculado del contexto y crece con su longitud. vLLM puede reutilizarla entre peticiones que comparten prefijo (*automatic prefix caching*).

## 📊 Cuánta memoria hace falta

Como punto de partida, los pesos ocupan parámetros × bits / 8: un modelo de 8B ocupa unos 16 GB en FP16, 8 GB en 8 bits y alrededor de 5 GB en Q4_K_M. A eso se suma la caché KV, que depende del contexto. Los tamaños reales de cada etiqueta están en la [biblioteca de Ollama](https://ollama.com/library/qwen3/tags).

La velocidad y la pérdida de calidad dependen del modelo, el hardware y la tarea: mídelas con `llama-bench` y con tus propios casos.

## 🛠️ Herramientas y Frameworks

### Frameworks de Optimización

#### 1. **GGUF (formato de llama.cpp, sucesor de GGML)**
- Formato de cuantización de llama.cpp
- Compatible con múltiples plataformas
- Optimizado para CPU y GPU

```bash
python convert_hf_to_gguf.py /path/to/model --outfile /output/model.gguf
```

#### 2. **AWQ (Activation-aware Weight Quantization)**
- Cuantización que considera activaciones
- Mejor precisión que PTQ estándar
- Especialmente bueno para GPUs

#### 3. **GPTQ (GPT Quantization)**
- Cuantización post-entrenamiento
- Mantiene alta calidad
- Compatible con [GPTQModel](https://github.com/ModelCloud/GPTQModel)

### Herramientas Prácticas

```bash
# Benchmark con llama.cpp
./build/bin/llama-bench -m model.gguf -p 512 -n 128 -t 8

# Perfilado de memoria
python -c "
import torch
from transformers import AutoModel
model = AutoModel.from_pretrained('model')
print(f'Model size: {sum(p.numel() for p in model.parameters()) / 1e6:.1f}M parameters')
print(f'Memory: {torch.cuda.memory_allocated()/1e9:.2f}GB')
"
```

## ⚠️ Consideraciones y Limitaciones

### Trade-offs Importantes

- **Precisión vs Velocidad:** Más cuantización = más velocidad pero menos precisión
- **Calidad vs Tamaño:** Modelos más pequeños pueden perder capacidades específicas
- **Hardware vs Software:** Optimizaciones dependen del hardware objetivo

### Errores Comunes

1. **Cuantización excesiva:** INT2/INT3 puede hacer modelos inutilizables
2. **Pruning agresivo:** Eliminar >50% puede causar colapso del rendimiento
3. **Ignorar fine-tuning:** Modelos optimizados necesitan ajuste posterior

### Mejores Prácticas

- ✅ **Probar exhaustivamente** después de optimizar
- ✅ **Monitorear calidad** con métricas automatizadas
- ✅ **A/B testing** entre versiones optimizadas
- ✅ **Documentar trade-offs** para stakeholders

## Referencias

- [llama.cpp Documentation](https://github.com/ggml-org/llama.cpp)
- [Hugging Face Optimum](https://huggingface.co/docs/optimum/index)
- [vLLM Performance Guide](https://docs.vllm.ai/en/latest/)
- [GPTQ Paper](https://arxiv.org/abs/2210.17323)

## 📚 Próximos Pasos

Después de optimizar modelos, considera:

1. **[Chatbots Locales](chatbots_locales.md)** - Construir interfaces conversacionales
2. **[Prompt Engineering](prompt_engineering.md)** - Técnicas para mejores resultados
3. **[Deployment en Producción](despliegue_kubernetes.md)** - Servir modelos optimizados a escala

---

*¿Has optimizado algún modelo LLM? Comparte tus experiencias y mejores prácticas en los comentarios.*