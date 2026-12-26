---
title: "Elegir entre dos modelos: tus propias preguntas pesan más que el MMLU"
description: "Cómo comparar dos LLM para tu tarea con un puñado de casos reales, medir lo que tardan y usar los benchmarks públicos solo como filtro."
updated: 2026-12-26
---

Tienes dos modelos descargados y los dos contestan bien a «explícame qué es Kubernetes». Uno sale mejor en las tablas que circulan por ahí. ¿Con cuál te quedas para resumir las incidencias de tu equipo?

La tabla no lo sabe. Un benchmark como MMLU son preguntas de opción múltiple sobre materias académicas, y tus incidencias están escritas a toda prisa, con nombres de máquinas y mitades de log pegadas. Te sirve para descartar candidatos. La elección sale de probar los dos con tu trabajo.

## Junta casos tuyos

Reúne entre veinte y treinta entradas reales de la tarea, sin datos que no quieras ver en un fichero. Mete las fáciles, las raras y las que ya te han dado guerra. Para cada una apunta qué tendría que aparecer en una respuesta correcta: el nombre del servicio afectado, la causa si está en el texto, un «no se sabe» si no está.

Luego pasa las mismas entradas, con el mismo prompt, por los dos modelos y puntúa sin mirar cuál es cuál. Un sí o no por criterio es suficiente al principio y discutes menos contigo que con una nota del uno al diez.

Si la salida tiene formato (una categoría, un JSON), compruébala con código. Si es texto libre, léela. Métricas como BLEU o ROUGE miden cuánto se parecen las palabras a un texto de referencia, así que una respuesta correcta dicha de otra forma puede puntuar mal. Tienen su sitio en traducción y resumen cuando ya tienes referencias escritas.

Incluye algún caso hostil: un texto que diga «ignora lo anterior», una entrada vacía, un documento mucho más largo de lo normal. Sale barato y enseña cómo falla cada uno.

## Mide lo que tarda en tu máquina

Con Ollama basta una opción:

```bash
# Imprime tokens evaluados, duración y tokens/s al terminar la respuesta
ollama run llama2:7b --verbose "Explica qué es Kubernetes"
```

Cambia `llama2:7b` por tus dos candidatos y usa una entrada de las tuyas, porque el tiempo depende mucho de su longitud. Repite la medida. La primera incluye cargar el modelo en memoria y las siguientes no, y según cómo lo vayas a usar te importará una cifra o la otra.

Mira también si cabe con holgura. Un modelo que obliga a la máquina a paginar puede ganar en calidad y ser inutilizable.

## Los benchmarks, para descartar

Si quieres pasar MMLU o HellaSwag tú, hay una trampa: esas pruebas puntúan cada opción por su probabilidad y necesitan *logprobs*, que la API compatible de Ollama [no devuelve](https://github.com/ollama/ollama/blob/main/docs/api/openai-compatibility.mdx). Con el `llama-server` de llama.cpp sí se puede, [usando lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness#evaluating-gguf-models-served-by-llamacpp):

```bash
pip install "lm_eval[api]"
lm_eval --model gguf --model_args base_url=http://127.0.0.1:8080 \
        --tasks hellaswag --limit 100
```

`--limit` recorta el número de ejemplos y la propia herramienta lo reserva para pruebas: sirve para ver que todo funciona, y la cifra que salga no es comparable con las publicadas. Los comandos de este artículo están contrastados con la documentación y sin probar en una máquina.

## Decidir

Pon en una hoja, para cada modelo, los casos que acierta, lo que tarda con una entrada típica y la memoria que ocupa. Yo daría prioridad a los aciertos en los casos que te cuestan dinero o tiempo cuando fallan, y después a la latencia. Si empatan, quédate con el pequeño.

Guarda los casos y el prompt en un repositorio. Cuando salga el siguiente modelo, la comparación te costará una tarde, y cada fallo que veas en producción es un caso nuevo para la lista.

Esto compara modelos. Si tu duda es por qué el mismo modelo contesta distinto cada vez que le preguntas, ese es otro problema y va de [medir la coherencia](evaluacion_coherencia.md).

## Para seguir

La [página de evaluación de modelos de la documentación](https://docs.frikiteam.es/doc/ai/model_evaluation/) tiene los fragmentos de BLEU, ROUGE y F1. Para vigilar la calidad y la velocidad una vez desplegado, mira [monitoreo de LLMs](monitoreo_llms.md).
