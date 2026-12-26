---
title: "Tu modelo contesta distinto cada vez: cómo medir cuánto puedes fiarte"
description: "Temperatura, semilla y preguntas reformuladas: una forma sencilla de medir si un LLM responde lo mismo cuando debería."
updated: 2026-12-26
---

Preguntas a tu asistente si un servicio se puede reiniciar en horario de oficina y te dice que sí. Lo preguntas otra vez, casi con las mismas palabras, y ahora recomienda esperar a la noche. Ninguna de las dos respuestas da error. Si solo hubieras hecho la primera pregunta, te la habrías creído.

Antes de poner un modelo a contestar a otros, conviene saber cuánto se mueve.

## Repite la misma pregunta

Lo primero es lo más tonto: hacerla muchas veces y contar las respuestas distintas. Para poder contarlas, pide una respuesta cerrada.

```bash
for i in $(seq 20); do
  curl -s http://localhost:11434/api/generate -d '{
    "model": "llama3.1:8b",
    "prompt": "¿Cuál es el puerto por defecto de PostgreSQL? Responde solo el número.",
    "stream": false,
    "options": {"temperature": 0.7}
  }' | jq -r '.response'
done | sort | uniq -c
```

Sin probar en una máquina: contrastado con la documentación de la API.

Fíjate en dónde va `temperature`. En la API de Ollama los parámetros del modelo van [dentro de `options`](https://github.com/ollama/ollama/blob/main/docs/api.md). Si la pones suelta en el JSON, puedes pasarte una tarde comparando temperaturas que nunca se aplicaron.

Después baja la temperatura a 0 y repite. También puedes fijar `"seed"` en `options` para intentar que la salida sea reproducible. No des por hecho que seguirá siendo idéntica al cambiar de versión del modelo, del programa que lo sirve o de máquina.

## Pregunta lo mismo de otra manera

Que repita siempre la misma respuesta no la hace correcta. Puede estar equivocado con una constancia admirable. Por eso el segundo paso es reformular: «¿en qué puerto escucha PostgreSQL?», «tengo que abrir el cortafuegos para mi Postgres, ¿qué puerto?». Y alguna pregunta con trampa, que dé por hecho algo falso, para ver si lo corrige o te sigue la corriente.

Aquí la temperatura a 0 no te salva, porque el cambio está en la entrada. Si dos formas de preguntar dan respuestas incompatibles, has encontrado justo lo que un usuario real va a provocar sin querer.

## Cómo puntuarlo

Con respuestas cerradas es fácil: la fracción de veces que sale la respuesta correcta. Con texto libre se complica. Comparar palabras compartidas (similitud de Jaccard) es barato y engaña: «reinicia el servicio» y «no reinicies el servicio» comparten casi todo. Para algo serio, lee una muestra, o pide respuestas con estructura y compara los campos que importan.

No hay un umbral universal. Una respuesta de redacción puede variar todo lo que quiera. Una que decide si se borra algo no debería variar nunca, y si varía, la decisión no la puede tomar el modelo solo.

## Que no cambie sin avisar

Guarda las preguntas y sus respuestas aceptadas, y vuelve a pasarlas cuando toques algo: el modelo, la versión de Ollama, el prompt de sistema. Con Ollama, `ollama list` muestra el identificador de cada modelo descargado; apúntalo junto a los resultados para saber contra qué pasaron. Con una API externa, pide una versión concreta del modelo si el proveedor la ofrece y repite la batería de vez en cuando aunque no hayas cambiado nada.

Para los sesgos sirve el mismo método: dos preguntas idénticas que solo cambian el nombre o el género de la persona, y lees las diferencias. Contar si aparece la palabra «mujer» u «hombre» no dice gran cosa.

Si las respuestas bailan demasiado, yo probaría en este orden: temperatura más baja, un prompt que fije el formato y diga qué hacer cuando no sabe, y darle el documento del que debe sacar el dato en lugar de confiar en su memoria.

## Para seguir

Para comparar un modelo con otro, mira [cómo elegir entre dos modelos](model_evaluation.md). La [página de coherencia de la documentación](https://docs.frikiteam.es/doc/ai/evaluacion_coherencia/) tiene un esquema en Python con estabilidad, hechos, sesgos y deriva, para completar a tu medida.
