---
title: "Ollama, LM Studio, llama.cpp o vLLM: cuál instalar para un modelo en local"
description: "Cuatro herramientas que se solapan y una pregunta que las separa: quién va a usar el modelo y desde dónde."
updated: 2026-12-26
---

Quieres ejecutar un modelo en tu máquina, buscas cómo y te salen cuatro nombres. Las comparativas los ponen en la misma tabla, como si fueran cuatro marcas de lo mismo, y no lo son.

La pregunta que ahorra tiempo es quién va a usar ese modelo.

## Si eres tú, desde una ventana

[LM Studio](lm_studio.md). Buscas modelos, los descargas y chateas sin escribir un comando, y la aplicación te avisa de si un modelo es demasiado grande para tu equipo. Sirve muy bien para lo que casi todo el mundo necesita al principio, que es averiguar si un modelo en local le resulta útil. La aplicación no es de código abierto; si eso te importa, pasa a la siguiente.

## Si es un script, un editor o un servicio tuyo

[Ollama](ollama_basics.md). Se maneja desde la terminal, baja modelos por nombre y deja una API en marcha a la que apuntar tus programas. Es la que instalaría si no tuviera ninguna razón para elegir otra.

```bash
curl -fsSL https://ollama.com/install.sh | sh
ollama run llama3.2
```

El script es el de Linux; para macOS y Windows se [descarga la aplicación](https://ollama.com/download). No se han probado aquí.

## Si quieres decidir los ajustes

[llama.cpp](llama_cpp.md). Eliges el fichero GGUF, el contexto, cuántas capas van a la GPU y, si hace falta, con qué backend lo compilas. No es obligatorio compilar nada: hay [paquetes y binarios](https://github.com/ggml-org/llama.cpp/blob/master/docs/install.md). Tiene sentido con hardware raro o justo, o cuando ya sabes qué quieres cambiar y la herramienta de encima no te deja.

LM Studio usa llama.cpp para los modelos GGUF, así que pasar de uno a otro cambia sobre todo cuánto decides tú.

## Si lo van a usar muchos a la vez

Aquí entra [vLLM](https://docs.vllm.ai/), que está pensado para otra cosa: atender muchas peticiones simultáneas sacando partido a una o varias GPU de servidor. Pide más trabajo de montaje y, según sus [requisitos](https://docs.vllm.ai/en/stable/getting_started/installation/gpu/), funciona en Linux, no en Windows de forma nativa. Para una sola persona en su portátil es complicarse sin ganar nada.

## Lo que no cambia al elegir

Las cuatro pueden exponer una API al estilo de OpenAI. Si escribes tu código contra ella y dejas la dirección y el nombre del modelo en la configuración, cambiar de herramienta más adelante cuesta poco. Por eso no le daría muchas vueltas: empieza por la que encaje hoy.

Tampoco cambia la memoria. Ninguna hace que quepa un modelo que no cabe, y todas van lentas cuando parte de él acaba en la CPU. Antes de culpar a la herramienta, mira [si el modelo cabe en la GPU](model_optimization.md).

Y en todas, abrir esa API a la red es una decisión aparte. Comprueba si pide clave antes de cambiar la dirección en la que escucha, porque lo habitual es que de fábrica no la pida.

## Para seguir

Si lo que quieres es repartir un modelo entre varias máquinas, mira [MeshLLM](meshllm.md). La tabla comparativa está en la [página de ecosistemas de la documentación](https://docs.frikiteam.es/doc/ai/local_ecosystems/).
