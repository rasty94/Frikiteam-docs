---
title: "Probar modelos en local sin abrir la terminal con LM Studio"
description: "Elegir un modelo que quepa en tu equipo, compararlo con tus preguntas y conectarlo a tu código con la API local de LM Studio."
updated: 2026-12-26
---

Quieres saber si un modelo en local te sirve para algo antes de montar nada. No buscas un servicio ni un contenedor: buscas descargar uno, hacerle tres preguntas de las tuyas y, si no convence, probar otro.

[LM Studio](https://lmstudio.ai/) está hecho para eso. Es una aplicación de escritorio para Windows, macOS y Linux, gratuita [también para usarla en el trabajo](https://lmstudio.ai/blog/free-for-work), aunque el código de la aplicación no es abierto.

Antes de instalarla, mira los [requisitos](https://lmstudio.ai/docs/app/system-requirements). En Mac necesita Apple Silicon y macOS 14 o posterior; los Mac con Intel quedan fuera. En un PC x86 con Windows la CPU tiene que soportar AVX2, y en Linux se distribuye como AppImage y pide Ubuntu 20.04 o más nuevo. Se recomiendan 16 GB de RAM.

## Elegir qué descargar

En la pestaña **Discover** buscas un modelo por nombre y aparecen sus variantes, con distintos niveles de cuantización. Cuanto menor es el número, menos ocupa y más se recorta la calidad. Si no sabes por dónde empezar, coge la variante Q4_K_M de un modelo que tu equipo cargue con holgura.

La aplicación te marca si cabe entero en la GPU, solo en parte o si probablemente es demasiado grande. Fíate de esa etiqueta para descartar. Un modelo repartido entre tarjeta y RAM funciona, pero bastante más despacio. En un Mac verás además versiones MLX, preparadas para Apple Silicon.

## Cargar y comparar

En la pestaña **Chat** eliges el modelo en el selector de arriba y se carga en memoria. Antes de cargarlo puedes tocar dos ajustes que importan: la longitud de contexto, que es cuánta conversación o documento recuerda, y el *GPU offload*, cuántas capas van a la tarjeta. Los dos cuestan memoria. Si la carga falla, baja primero el contexto.

Para comparar dos modelos, usa las mismas preguntas y que sean de tu trabajo: un error real que ya sepas resolver, un script que puedas revisar, un texto que tengas que resumir. Un acertijo de internet no te dice nada sobre si te va a ayudar el lunes.

## Conectarlo a tu código

Cuando tengas uno que te convenza, en la pestaña **Developer** se activa el [servidor local](https://lmstudio.ai/docs/developer/core/server). Escucha en el puerto 1234 e imita la API de OpenAI. Primero pregunta qué modelos tiene, porque el nombre exacto hace falta en las peticiones:

```bash
curl http://localhost:1234/v1/models
```

Con ese identificador, cualquier programa que use el SDK de OpenAI funciona cambiando la dirección:

```python
from openai import OpenAI

# La clave es de relleno mientras no actives la autenticación
client = OpenAI(base_url="http://localhost:1234/v1", api_key="lm-studio")
modelo = client.models.list().data[0].id

respuesta = client.chat.completions.create(
    model=modelo,
    messages=[{"role": "user", "content": "Explica qué es un Deployment de Kubernetes"}],
)
print(respuesta.choices[0].message.content)
```

Lo mismo se puede hacer desde la terminal con `lms`, que [viene con la aplicación](https://lmstudio.ai/docs/cli): `lms server start` arranca el servidor y `lms ps` dice qué hay cargado.

Puedes ofrecer ese servidor al resto de tu red con la opción *Serve on Local Network* o con [`lms server start --bind 0.0.0.0`](https://lmstudio.ai/docs/developer/core/server/serve-on-network). Por defecto no pide credenciales, así que antes activa los [tokens de API](https://lmstudio.ai/docs/developer/core/authentication) en los ajustes del servidor.

El ejemplo de Python no está probado: se apoya en la documentación de LM Studio.

## Cuándo no la usaría

Para algo que tenga que estar siempre encendido en un servidor sin pantalla, mi primera opción sería Ollama o llama.cpp. LM Studio tiene un modo sin interfaz, [llmster](https://lmstudio.ai/docs/developer/core/headless), pero si tu punto de partida es la automatización, la ventana que hace cómoda a esta aplicación no te aporta nada.

## Para seguir

Si ya sabes que lo tuyo es la terminal, empieza por [Ollama](ollama_basics.md). Los parámetros de carga y muestreo y la CLI completa están en la [página de LM Studio de la documentación](https://docs.frikiteam.es/doc/ai/lm_studio/).
