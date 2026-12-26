---
title: "vLLM para un equipo entero: la memoria se te va en el contexto"
description: "Cómo pasar de un modelo que te responde a ti a uno que aguanta a varias personas a la vez, y qué tocar cuando la GPU dice que no cabe."
updated: 2026-12-26
---

Tienes un modelo funcionando en [Ollama](ollama_basics.md), te responde bien y alguien del equipo pregunta si puede usarlo también. Luego otro. A la quinta persona las respuestas hacen cola, y la sensación es que falta GPU.

Antes de comprar otra conviene saber en qué se gasta la que tienes. Cada conversación en curso guarda en memoria de vídeo un estado por cada token que lleva leído y escrito, lo que se llama KV cache. Los pesos del modelo ocupan lo mismo con un usuario que con cien. La cache crece con cada uno.

[vLLM](https://docs.vllm.ai/en/stable/) está hecho para ese reparto. Trocea la cache en bloques que asigna según se van llenando, y mete peticiones nuevas en el lote en cuanto otra termina, sin esperar a que acaben todas. Con una sola petición no notarás gran cosa. La diferencia aparece con muchas a la vez.

## Arrancarlo

En Linux con una GPU NVIDIA y el soporte de contenedores instalado, lo más cómodo es la imagen oficial:

```bash
docker run --runtime nvidia --gpus all \
  -v ~/.cache/huggingface:/root/.cache/huggingface \
  -p 127.0.0.1:8000:8000 \
  --ipc=host \
  vllm/vllm-openai:v0.36.0 \
  --model Qwen/Qwen3-0.6B
```

El volumen evita descargar los pesos en cada arranque, y `--ipc=host` le da la memoria compartida que necesita. El modelo del ejemplo es diminuto a propósito: primero comprueba que la GPU, el driver y el contenedor se entienden, y después pon el tuyo.

Lo que levanta habla la API de OpenAI, así que tus clientes solo cambian la URL base:

```bash
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "Qwen/Qwen3-0.6B", "messages": [{"role": "user", "content": "Hola"}]}'
```

El puerto va atado a `127.0.0.1` por una razón. vLLM tiene `--api-key`, pero [solo protege las rutas `/v1`, `/v2`, `/inference` y `/cohere`](https://docs.vllm.ai/en/stable/usage/security/). Hay otras que quedan abiertas. Para que entre el equipo, pon delante un proxy que deje pasar lo justo, o un gateway como [LiteLLM](litellm.md), que además reparte claves por persona.

## Cuando dice que no cabe

El primer arranque con un modelo de verdad suele acabar en falta de memoria. vLLM carga los pesos y reserva el resto para cache, y por defecto intenta que quepa al menos una petición con el contexto máximo que anuncia el modelo. Si anuncia 128.000 tokens, eso es mucha memoria para un caso que quizá no se dé nunca.

La palanca que primero tocaría es esa:

```bash
--max-model-len 8192
```

Pon el tamaño que de verdad usan tus peticiones, sumando pregunta y respuesta. Lo que sobra se convierte en sitio para más gente a la vez.

La segunda es `--gpu-memory-utilization`, la fracción de la tarjeta que puede ocupar (0,92 por defecto). Súbela si la GPU es solo para esto y bájala si la comparte. Ojo con dos instancias en la misma tarjeta: cada una calcula sobre el total, así que dos al 0,9 no conviven.

Si todavía no llega, hay versiones del mismo modelo cuantizadas, con los pesos en 4 u 8 bits, que ocupan bastante menos. Se pierde algo de calidad y conviene comprobarlo con tus preguntas. También se puede comprimir solo la cache con `--kv-cache-dtype fp8`, útil cuando el problema son los contextos largos.

Una cosa que ya no tienes que activar es el prefix caching, que reutiliza el cálculo de los principios idénticos. Viene puesto. Para aprovecharlo, deja al principio del prompt lo que todos comparten (las instrucciones, los ejemplos) y al final lo que cambia.

## Y con varias GPU

`--tensor-parallel-size 4` reparte un modelo entre cuatro tarjetas de la misma máquina. Úsalo cuando el modelo no quepa en una. Si cabe, cuatro instancias independientes detrás de un balanceador suelen rendir más, porque no pierden tiempo hablando entre ellas en cada capa.

## Saber si has mejorado

No te fíes de la sensación ni de las cifras de otro. Con el servidor levantado, vLLM trae su propio banco de pruebas, que puedes lanzar dentro del contenedor con `docker exec`:

```bash
vllm bench serve \
  --model Qwen/Qwen3-0.6B \
  --dataset-name random \
  --random-input-len 1024 --random-output-len 256 \
  --num-prompts 200 --request-rate 5
```

Ajusta las longitudes y el ritmo a lo que hará tu equipo, mira cuánto tarda en salir el primer token y cuántos tokens por segundo salen en total, y cambia un parámetro cada vez. Con el servidor en producción, la señal de que te quedas corto está en `/metrics`: `vllm:num_requests_waiting` creciendo y `vllm:kv_cache_usage_perc` pegado al máximo.

Los comandos de arriba salen de la documentación y no se han lanzado en una máquina para escribir esto.

## Para seguir

La [página de vLLM en la documentación](https://docs.frikiteam.es/doc/ai/vllm/) entra en PagedAttention, los formatos de cuantización y el paralelismo entre nodos. Si lo vas a llevar a un clúster, sigue por [vLLM en Kubernetes](despliegue_kubernetes.md).
