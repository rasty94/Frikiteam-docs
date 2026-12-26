---
title: "Tu modelo local va lento: cómo saber si cabe en la GPU"
description: "Cómo ver si Ollama está usando la CPU, cuánto ocupa de verdad un modelo y qué ajustar: cuantización, contexto y caché KV."
updated: 2026-12-26
---

Descargas un modelo, le haces la primera pregunta y las palabras salen de una en una. La GPU apenas se calienta y la CPU está al máximo. Casi siempre significa lo mismo: el modelo no cabe entero en la memoria de la tarjeta.

Se comprueba en un segundo, con el modelo recién usado:

```bash
ollama ps
```

La columna `PROCESSOR` lo dice. Con `100% GPU` está todo dentro. Algo como `48%/52% CPU/GPU` [significa que se ha repartido](https://docs.ollama.com/faq) entre la tarjeta y la RAM, y la parte que va por la CPU marca el ritmo.

## Cuánto ocupa de verdad

El peso de un modelo sale de multiplicar sus parámetros por los bits con que se guarda cada uno. Cuantizar es guardarlos con menos bits. Un ejemplo con los tamaños que publica Ollama para [Qwen3 de 8B](https://ollama.com/library/qwen3/tags): 16 GB en FP16, 8,9 GB en Q8 y 5,2 GB en Q4_K_M.

Lo que igual no sabías es que ya estás usando un modelo cuantizado. `ollama pull qwen3:8b` baja la versión Q4_K_M. Las demás se piden con la etiqueta completa, como `qwen3:8b-q8_0`.

Mi punto de partida sería Q4_K_M. Subir a Q8 tiene sentido si te sobra memoria y en tus pruebas notas la diferencia; FP16 para servir un modelo en casa casi nunca. Y antes que un modelo grande muy recortado, probaría uno algo más pequeño en Q4, comparando los dos con las preguntas que tú le vas a hacer. Ninguna tabla de «calidad conservada» sirve para tu caso.

## El contexto también ocupa

A los pesos hay que sumar la caché KV, donde se guarda lo ya procesado de la conversación. Crece con el contexto, y es la razón de que un modelo que cabía deje de caber cuando subes la ventana.

Ollama elige [la ventana por defecto según la VRAM](https://docs.ollama.com/context-length): 4k por debajo de 24 GiB, 32k entre 24 y 48, y 256k a partir de ahí. Si con 4k se te queda corto (lo notarás en que olvida el principio de un documento largo), súbelo, pero sabiendo que lo pagas en memoria.

Se puede recortar esa factura guardando la caché con menos precisión:

```bash
OLLAMA_CONTEXT_LENGTH=8192 OLLAMA_KV_CACHE_TYPE=q8_0 ollama serve
```

Según la documentación de Ollama, `q8_0` usa más o menos la mitad de memoria que el valor por defecto con una pérdida muy pequeña, y necesita Flash Attention, que Ollama activa solo cuando el hardware lo soporta. La variable afecta a todos los modelos que sirva ese proceso. Si usas Ollama como servicio de systemd, las variables van en la unidad y no en tu terminal.

## Si el modelo no está en la biblioteca

Para un modelo de Hugging Face o uno afinado por ti, la cuantización se hace con [llama.cpp](https://github.com/ggml-org/llama.cpp/tree/master/tools/quantize): se convierte a GGUF en FP16 y después se reduce. Ollama no cuantiza un GGUF al importarlo, así que este paso va antes.

```bash
./build/bin/llama-quantize model-f16.gguf model-Q4_K_M.gguf Q4_K_M

# Medir la velocidad en tu máquina
./build/bin/llama-bench -m model-Q4_K_M.gguf -p 512 -n 128
```

Muchas guías antiguas hablan de `convert.py` y `./quantize`; esos nombres ya no son los actuales.

La poda y la destilación también reducen modelos, pero implican entrenar. Para ejecutar en casa uno que ya existe no te hacen falta: elige tamaño, cuantización y contexto, por ese orden, y mira `ollama ps` después de cada cambio.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

- [Optimización de modelos en la documentación](https://docs.frikiteam.es/doc/ai/model_optimization/), con las técnicas que aquí no entran y vLLM para servir a varios usuarios
- [Chatbots locales](chatbots_locales.md), para ponerle una interfaz
