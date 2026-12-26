---
title: "Juntar las GPU de casa para un modelo que no cabe en ninguna"
description: "Qué hace Mesh LLM, cómo montar una malla entre tus máquinas sin dejarla abierta y cuándo no merece la pena."
updated: 2026-12-26
---

Un portátil con Apple Silicon, un sobremesa con una NVIDIA, un mini PC en un armario. Cada uno carga un modelo modesto y ninguno puede con el que te gustaría probar, aunque sumando memoria sí saldría la cuenta.

[Mesh LLM](https://github.com/Mesh-LLM/mesh-llm) intenta sumarla. Une las máquinas en una red entre iguales y ofrece una sola API compatible con OpenAI en `http://localhost:9337/v1`. Si un modelo cabe en un nodo, se sirve ahí. Si no cabe en ninguno, reparte sus capas entre varios.

Ese reparto tiene un precio. Cada token que se genera obliga a pasar datos de una máquina a la siguiente, así que la red pasa a formar parte del modelo. Con cable en la misma casa es razonable intentarlo. Por wifi o a través de internet, espera algo lento. Y si lo que quieres cabe en una sola máquina, usa [Ollama](ollama_basics.md) y ahórrate todo lo demás.

El proyecto además es joven y se declara experimental. Ha separado su motor a otro repositorio y ha sacado funciones a plugins, así que contrasta los comandos con su [documentación](https://github.com/Mesh-LLM/mesh-llm/blob/main/mesh/docs/CLI.md) antes de automatizar nada.

## Montar la malla

En cada máquina:

```bash
curl -fsSL https://meshllm.cloud/install.sh | bash
mesh-llm setup
```

Es un script de internet ejecutado directamente. Si prefieres leerlo antes, descárgalo a un fichero y míralo.

En la primera, arranca con un modelo:

```bash
mesh-llm serve --model Qwen3-8B-Q4_K_M
```

Imprime un token de invitación. En las demás:

```bash
mesh-llm serve --join <token>
```

Una máquina que solo vaya a preguntar, sin poner cómputo, entra con `mesh-llm client --join <token>`. Y todas ven los mismos modelos en la misma dirección:

```bash
curl -s http://localhost:9337/v1/models
```

## El token no es una contraseña

Aquí es fácil equivocarse. No publicar la malla suena a privada, y no lo es. La documentación dice que el token sirve para encontrarse y conectar, y que tenerlo no autoriza ni prohíbe nada. El tráfico va cifrado, pero eso no decide quién puede participar. Quien ejecuta parte del cálculo ve lo que procesa.

Para que solo entren tus máquinas hay que activar el [control de admisión](https://github.com/Mesh-LLM/mesh-llm/blob/main/mesh/docs/MESHES.md#ownership-and-admission-control). Cada nodo tiene una clave de propietario:

```bash
mesh-llm auth init
mesh-llm auth status
```

Con los identificadores que correspondan, en cada nodo dices en quién confías y que no acepte a nadie más:

```bash
mesh-llm auth trust add <owner-id>
mesh-llm auth trust policy allowlist
```

Reinicia los nodos para que la política entre en vigor. Trata igualmente el token como información sensible.

Hay dos opciones que dejaría quietas mientras pruebas. `--publish` anuncia tu malla para que otros la descubran, y `serve --auto` te une a una malla pública. La segunda es una forma rápida de curiosear, sabiendo que tus prompts pueden acabar en el ordenador de un desconocido.

## Repartir un modelo grande

Los modelos que se reparten se publican troceados en Hugging Face, para que cada nodo descargue solo sus capas:

```bash
mesh-llm serve --model hf://meshllm/<repositorio>@<revision> --split
```

Fija siempre la revisión. Y ten en cuenta que la cadena necesita a todos sus eslabones: el modelo no atiende hasta que cada nodo implicado está listo, y si apagas el portátil que tenía un tramo, deja de estar completo.

Si algún nodo no ve a los otros y esa máquina tiene Docker o varias interfaces de red, puede estar anunciando la dirección equivocada. `--bind-ip` fija cuál usar.

Nada de lo anterior se ha comprobado sobre hardware para este texto: es lo que describe el proyecto a fecha de su versión 0.81.

## Para seguir

La [página de Mesh LLM en la documentación](https://docs.frikiteam.es/doc/ai/meshllm/) explica la arquitectura de red, el decodificado especulativo y las firmas de los binarios. Para situarlo junto a las opciones de un solo nodo, mira [los ecosistemas locales](local_ecosystems.md).
