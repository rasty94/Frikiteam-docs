---
title: "Un modelo de lenguaje en tu máquina, llamado desde tus scripts con Ollama"
description: "Instalar Ollama, bajar un modelo, pasarle un log por la tubería y llamarlo por HTTP sin dejar la API abierta a toda la red."
updated: 2026-12-26
---

Tienes un log con un error que no entiendes y te gustaría preguntárselo a un modelo. El problema es que ese log lleva nombres de servidores, usuarios y rutas que no quieres pegar en un chat de internet.

Con [Ollama](https://docs.ollama.com/) el modelo corre en tu máquina y lo usas como un comando más. En Linux se instala con su script:

```bash
curl -fsSL https://ollama.com/install.sh | sh
```

Si no te gusta canalizar un script a `sh`, descárgalo y léelo antes, o sigue la [instalación manual](https://docs.ollama.com/linux). Para macOS y Windows hay una [aplicación que se descarga](https://ollama.com/download).

## El primer modelo

```bash
ollama pull llama3.2
ollama run llama3.2
```

El primer comando descarga los pesos y el segundo abre una conversación en la terminal. [Llama 3.2](https://ollama.com/library/llama3.2) es un modelo pequeño, adecuado para comprobar que todo funciona antes de bajar varios gigas de otro. `ollama list` enseña lo que tienes descargado y `ollama rm` lo borra.

No esperes de un modelo pequeño lo que ves en los grandes comerciales. Resume y explica errores corrientes con soltura, pero también se inventa opciones de comandos con la misma seguridad. Lee lo que proponga antes de ejecutarlo.

## Pásale cosas por la tubería

Aquí es donde empieza a ser útil. `ollama run` acepta un texto por la entrada estándar y la instrucción como argumento:

```bash
journalctl -u nginx -n 50 --no-pager | ollama run llama3.2 "Explica los errores de este log"
```

Fíjate en el `-n 50`. El modelo solo ve lo que cabe en su ventana de contexto, que en una máquina con poca memoria de vídeo [es de 4.000 tokens por defecto](https://docs.ollama.com/context-length). Si le vuelcas un log entero, parte se queda fuera. Filtra primero con `grep` o `journalctl` y dale solo el trozo que importa.

## Desde un programa

Mientras Ollama está en marcha escucha en el puerto 11434, y cualquier cosa que sepa hacer una petición HTTP puede usarlo:

```bash
curl http://localhost:11434/api/generate -d '{
  "model": "llama3.2",
  "prompt": "Qué hace el comando ss -tlnp",
  "stream": false
}'
```

El texto viene en el campo `response` del JSON. Sin `"stream": false` la respuesta llega a trozos, un objeto por línea, que es lo que quieres en una interfaz y un estorbo en un script.

Si ya tienes código escrito con el SDK de OpenAI, no hace falta rehacerlo: apunta `base_url` a `http://localhost:11434/v1/` y pon cualquier cadena como clave. La [compatibilidad](https://docs.ollama.com/api/openai-compatibility) cubre una parte de la API, así que comprueba que están las funciones que usas.

## Antes de abrirlo a la red

Por defecto Ollama [solo escucha en `127.0.0.1`](https://docs.ollama.com/faq). Para usarlo desde otro equipo se cambia con `OLLAMA_HOST`, que en un Linux con systemd va en el servicio y no en tu terminal:

```bash
sudo systemctl edit ollama.service
# Añade:
# [Service]
# Environment="OLLAMA_HOST=0.0.0.0:11434"
sudo systemctl restart ollama
```

La API local no pide contraseña. Con ese cambio, cualquiera que llegue al puerto puede usar tu GPU, descargar modelos y borrarlos. Limita el puerto en el cortafuegos a las máquinas que lo necesiten, o déjalo en local y entra por un túnel SSH. Nunca lo publiques en internet tal cual.

Ojo también con la imagen oficial de Docker: dentro del contenedor ya escucha en todas las interfaces, de modo que lo que publiques con `-p` queda expuesto igual. Con `-p 127.0.0.1:11434:11434` se queda en tu equipo.

Los comandos no están probados en una máquina; se han contrastado con la documentación de Ollama.

## Para seguir

Si las respuestas salen de una en una, mira [cómo saber si el modelo cabe en la GPU](model_optimization.md). Para darle acceso a tus propios documentos está el [RAG en local](rag_basics.md), y la [página de Ollama en la documentación](https://docs.frikiteam.es/doc/ai/ollama_basics/) recoge la gestión de modelos, Docker y Kubernetes.
