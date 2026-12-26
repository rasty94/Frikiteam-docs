---
title: "Un prompt que un script pueda usar: clasificar tickets con un modelo local"
description: "De «clasifica esto» a una respuesta con formato fijo: instrucciones claras, ejemplos, esquema JSON y casos de prueba con Ollama."
updated: 2026-12-26
---

Quieres que un script lea cada ticket que entra y lo mande a la cola correcta. Pruebas en el chat con «clasifica esto: la aplicación se cierra al pulsar enviar» y la respuesta es buena. En el script, en cambio, un día llega `Bug`, otro `Es un error funcional.` y otro un párrafo entero con disculpas. Tu `if` no entiende ninguno de los tres.

El problema no es que el modelo no sepa qué es un fallo. Es que no le has dicho qué esperas recibir.

## Di las opciones y qué hacer con las dudas

Un prompt para una máquina se escribe como una especificación: qué hay que hacer, entre qué valores se elige, qué significa cada uno y qué pasa cuando no está claro.

```text
Clasifica un ticket de soporte en una categoría:
- bug: algo que funcionaba o debería funcionar falla
- mejora: piden algo que no existe
- docs: el problema está en la documentación
- consulta: preguntan cómo hacer algo
Si encajan dos, elige la que obliga a actuar antes.
```

La última línea es la que más se olvida. Sin ella, cada caso dudoso se resuelve a suertes.

## Enseña un par de casos

Cuando la frontera entre dos categorías es tuya y no del diccionario, dos o tres ejemplos la explican mejor que otro párrafo. A esto se le llama few-shot. Elige los casos que se confunden, no los evidentes: un «no encuentro cómo exportar» que en tu equipo cuenta como consulta, aunque el usuario lo escriba como una queja.

## No pidas el formato, impónlo

«Responde solo con JSON» ayuda, pero sigue siendo un ruego. Ollama admite un [esquema JSON en el campo `format`](https://docs.ollama.com/capabilities/structured-outputs) y restringe la respuesta a ese esquema. Guarda esto como `clasifica.py`:

```python
import json
import requests

SISTEMA = """Clasifica un ticket de soporte en una categoría:
- bug: algo que funcionaba o debería funcionar falla
- mejora: piden algo que no existe
- docs: el problema está en la documentación
- consulta: preguntan cómo hacer algo
Si encajan dos, elige la que obliga a actuar antes."""

ESQUEMA = {
    "type": "object",
    "properties": {"categoria": {"enum": ["bug", "mejora", "docs", "consulta"]}},
    "required": ["categoria"],
}


def clasifica(ticket: str) -> str:
    r = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "llama3.2",
            "messages": [
                {"role": "system", "content": SISTEMA},
                {"role": "user", "content": ticket},
            ],
            "format": ESQUEMA,
            "options": {"temperature": 0},
            "stream": False,
        },
        timeout=120,
    )
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])["categoria"]


CASOS = [
    ("La aplicación se cierra al pulsar enviar", "bug"),
    ("Estaría bien poder exportar a CSV", "mejora"),
    ("El ejemplo de la guía de instalación da error", "docs"),
    ("¿Cómo cambio mi contraseña?", "consulta"),
]

for ticket, esperado in CASOS:
    obtenido = clasifica(ticket)
    print("ok " if obtenido == esperado else "MAL", obtenido, "|", ticket)
```

`temperature` a 0 hace que el modelo elija casi siempre lo más probable, que es lo que quieres para clasificar. Va dentro de `options`; puesto suelto en la petición, [la API](https://github.com/ollama/ollama/blob/main/docs/api.md) no lo usa.

El esquema garantiza la forma, no el acierto. Un `mejora` perfectamente formado puede ser un bug.

## Mide antes de retocar

Las cuatro líneas de `CASOS` son lo más útil del fichero. Sin ellas, cambias una frase del prompt, pruebas con el ticket que fallaba, ves que ahora sale bien y no te enteras de que has roto otros dos.

Amplíalas con tickets reales, sin datos personales, y añade cada fallo que aparezca. Cuando cambies de modelo, vuelve a pasarlas: un prompt afinado para uno no tiene por qué rendir igual en otro.

Si después de ejemplos claros sigue fallando en lo mismo, prueba un modelo mayor antes de escribir un prompt de dos pantallas. Y el texto del ticket lo escribe un desconocido: puede traer instrucciones dentro. Con el esquema lo peor que consigue es una categoría equivocada, así que no conectes esa categoría a nada destructivo.

El script no está probado contra un Ollama en marcha; las llamadas se han contrastado con la documentación.

## Para seguir

La [página de prompt engineering](https://docs.frikiteam.es/doc/ai/prompt_engineering/) desarrolla chain-of-thought, roles y encadenado de prompts. Si todavía no tienes un modelo local, empieza por [Ollama](ollama_basics.md).
