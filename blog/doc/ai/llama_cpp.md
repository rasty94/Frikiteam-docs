---
title: "Servir un modelo GGUF con llama.cpp cuando quieres decidir tú cada ajuste"
description: "Instalar llama.cpp sin compilar, levantar llama-server con contexto, capas en GPU y clave de API, y cuándo sí merece la pena compilarlo."
updated: 2026-12-26
---

Ya tienes un modelo funcionando en local y empiezan las preguntas que la herramienta cómoda contesta por ti: cuánto contexto reserva, cuántas capas van a la tarjeta, qué fichero exacto está cargando. O tienes un GGUF que has encontrado en Hugging Face y quieres servirlo tal cual.

Para eso está [llama.cpp](https://github.com/ggml-org/llama.cpp), un motor de inferencia escrito en C++ que trae su propio servidor. Lo que ganas es control. Lo que pierdes es que ahora las decisiones son tuyas. Yo lo uso con Inkling 2 Mini en una Radeon 780M, la gráfica integrada de un Ryzen 7 8745HS.

## Sin compilar, de entrada

La fama de que hay que compilarlo viene de lejos. Hoy hay [binarios ya hechos](https://github.com/ggml-org/llama.cpp/releases) y [paquetes](https://github.com/ggml-org/llama.cpp/blob/master/docs/install.md). En macOS o Linux con Homebrew basta con:

```bash
brew install llama.cpp
```

En Windows está en Winget.

## Levantar el servidor

```bash
llama-server -hf ggml-org/gemma-3-1b-it-GGUF --port 8080
```

`-hf` descarga el modelo de Hugging Face y lo carga. Es pequeño a propósito, para ver que todo arranca. Con un fichero tuyo, cambia esa opción por `-m ruta/al/modelo.gguf`.

Al abrir `http://localhost:8080` tienes una interfaz de chat, y en la misma dirección una API que imita a la de OpenAI:

```bash
curl http://localhost:8080/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"messages": [{"role": "user", "content": "Explica qué es un proxy inverso"}]}'
```

Pon siempre el puerto a mano. Las versiones recientes [usan el 9931 por defecto](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) y las anteriores usaban el 8080, así que un script que lo dé por supuesto puede dejar de funcionar al actualizar.

## Los ajustes que sí tocaría

Si no dices nada, llama-server toma la longitud de contexto del propio modelo y decide solo cuántas capas sube a la GPU. Con modelos que admiten contextos enormes, eso puede pedir más memoria de la que tienes. Fijarlos es lo primero:

```bash
llama-server -m modelo.gguf -c 8192 -ngl all --port 8080
```

`-c` es el contexto en tokens. `-ngl` son las capas en la tarjeta: `all` las sube todas, `auto` es el valor por defecto y un número concreto sirve para repartir cuando no cabe. Si falla al cargar, baja el contexto antes que las capas, porque lo que se queda en la CPU frena cada respuesta.

## Compartirlo en la red

El servidor solo escucha en `127.0.0.1`. Para que lleguen otros equipos necesita `--host 0.0.0.0`, y en ese momento ponle una clave, porque por defecto no tiene:

```bash
export LLAMA_API_KEY="$(openssl rand -hex 32)"
echo "$LLAMA_API_KEY"
llama-server -m modelo.gguf -c 8192 --host 0.0.0.0 --port 8080
```

Los clientes la mandan en la cabecera `Authorization: Bearer`. La clave viaja sin cifrar mientras no haya TLS delante, de modo que fuera de tu red ponlo detrás de un proxy inverso con HTTPS.

## Cuándo compilar

Cuando el binario que hay no aprovecha tu hardware o necesitas un backend que no trae. Los dos casos habituales son NVIDIA con CUDA y AMD o Intel con Vulkan:

```bash
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
cmake -B build -DGGML_CUDA=ON        # o -DGGML_VULKAN=ON
cmake --build build --config Release -j
```

Necesitas antes el CUDA Toolkit o el SDK de Vulkan, y los binarios quedan en `build/bin/`. La [guía de compilación](https://github.com/ggml-org/llama.cpp/blob/master/docs/build.md) detalla cada backend. En un Mac con Apple Silicon no hace falta ninguna opción: Metal viene activado.

Si nada de esto te apetece decidirlo, quédate con [Ollama](ollama_basics.md). No tiene mérito pelearse con los ajustes de un modelo que ya te iba bien.

El proyecto cambia deprisa: si una opción no existe en tu versión, mira `llama-server --help`.

## Para seguir

La cuantización y la medición de velocidad están en [cómo saber si un modelo cabe en la GPU](model_optimization.md). Todos los backends, el CLI y `llama-bench`, en la [página de llama.cpp de la documentación](https://docs.frikiteam.es/doc/ai/llama_cpp/).
