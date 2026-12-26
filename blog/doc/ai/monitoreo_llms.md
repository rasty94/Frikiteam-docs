---
title: "Tu servidor de inferencia va lento: cola, prompt largo o caché llena"
description: "Qué mirar en un LLM en producción con las métricas de vLLM: tiempo al primer token, cola, KV cache y respuestas cortadas."
updated: 2026-12-26
---

Tienes Prometheus, apuntas el scrape al servidor de inferencia, importas un panel de HTTP y lees «p95 de latencia: 47 segundos». No sabes si algo va mal. Una respuesta de 1.500 tokens tarda más que una de 50 aunque el servidor vaya igual de rápido, así que la duración total dice sobre todo cuánto texto se generó.

Para saber dónde se va el tiempo hay que partir la petición en dos. Primero el modelo procesa todo el prompt de golpe (prefill). Después genera la respuesta token a token (decode). El tiempo hasta el primer token, TTFT, incluye la espera en cola y el prefill, y es lo que el usuario siente como «no responde». El tiempo por token siguiente, TPOT, es la velocidad a la que ve aparecer el texto.

## Las métricas ya están ahí

vLLM publica métricas en `/metrics`, en el mismo puerto de la API. Antes de escribir ninguna consulta, mira qué expone la versión que tienes, porque los nombres han cambiado entre versiones y un panel que pregunta por una métrica inexistente dibuja un hueco sin dar error.

```bash
curl -s http://localhost:8000/metrics | grep '^# HELP vllm:'
```

Los nombres que siguen están contrastados con el [código de vLLM](https://github.com/vllm-project/vllm/blob/main/vllm/v1/metrics/loggers.py); las consultas, sin probar en un servidor. Empieza por el TTFT:

```promql
histogram_quantile(
  0.95,
  sum(rate(vllm:time_to_first_token_seconds_bucket[5m])) by (le, model_name)
)
```

## Si el TTFT sube, mira la cola

```promql
vllm:num_requests_waiting
vllm:kv_cache_usage_perc
sum(rate(vllm:num_preemptions_total[5m])) by (model_name)
```

Si hay peticiones esperando, falta capacidad. Si la cola está vacía y el TTFT sube igual, lo más probable es que estén entrando prompts más largos, algo habitual cuando un RAG empieza a meter demasiados fragmentos.

El KV cache es la memoria que ocupa el contexto de cada petición activa. Cuando se llena, vLLM deja peticiones en espera o expulsa alguna en curso para recalcularla después: eso son las *preemptions*. Que la caché vaya por el 90 % puede ser una máquina bien aprovechada. Que haya expulsiones sostenidas significa que ya te has pasado.

No te guíes por la utilización de GPU de `nvidia-smi`. Indica que hay algún kernel ejecutándose, sin decir cuánto del chip está ocupado.

## El fallo que no da error

Cuando una respuesta llega al límite de `max_tokens`, se corta a media frase, o deja un JSON sin cerrar, y devuelve un 200. Ningún panel de errores HTTP se entera.

```promql
sum(rate(vllm:request_success_total{finished_reason="length"}[15m]))
  / sum(rate(vllm:request_success_total[15m]))
```

Este es el panel que yo pondría el primer día, al lado del TTFT y la cola.

## De qué avisar

Pocas alertas, y cada una con algo que hacer al recibirla: el servidor no responde, hay cola sostenida varios minutos, hay expulsiones o el TTFT se ha degradado durante un rato. Los umbrales salen de tu tráfico normal, así que observa unos días antes de fijarlos. Una alerta por GPU al 100 % o por latencia total sonará cada vez que alguien pida un resumen largo.

## Con Ollama

Ollama no trae un `/metrics` de Prometheus. Sí devuelve en cada respuesta los [tiempos y el número de tokens](https://github.com/ollama/ollama/blob/main/docs/api.md), en nanosegundos: `eval_count` dividido entre `eval_duration` te da los tokens por segundo, y `load_duration` delata las cargas en frío. Para tener histograma hay que envolver las llamadas con un pequeño exporter; la documentación trae uno. Si lo que necesitas es gobernar colas y concurrencia, la decisión ya es cambiar de motor.

Un aviso si además quieres guardar prompts para revisar la calidad: la gente escribe en un chat nombres, direcciones y contraseñas. Redacta los datos personales antes de escribir a disco, muestrea en vez de guardarlo todo y borra pronto.

## Para seguir

La [página de monitoreo de la documentación](https://docs.frikiteam.es/doc/ai/monitoreo_llms/) tiene el resto del dashboard, las reglas de alerta, el cálculo de coste por token y el muestreo con redacción. El montaje de Prometheus y Grafana está en el [stack de observabilidad](../monitoring/observability_stack.md).
