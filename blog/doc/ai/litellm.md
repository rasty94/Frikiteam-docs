---
title: "Una clave por equipo para todos tus modelos, con presupuesto"
description: "Montar LiteLLM delante de tus proveedores de IA para saber quién gasta qué, poder cortar un acceso y no repartir las claves de verdad."
updated: 2026-12-26
---

Empiezas con la clave de un proveedor en un `.env`. Al cabo de unos meses está en tres repositorios, en el portátil de alguien que probaba cosas y en un script que nadie recuerda. Llega la factura, ha subido y no hay forma de saber de quién es cada euro. Cambiar la clave rompería todo a la vez.

[LiteLLM](https://docs.litellm.ai/) resuelve esto poniéndose en medio. Es un proxy que habla la API de OpenAI hacia tus aplicaciones y, por detrás, la de cada proveedor. Las claves reales solo las tiene él. A cada equipo le das una suya, con los modelos que puede usar y un tope de gasto. Yo lo uso sobre todo por el balanceo, el enrutado entre modelos y los guardarraíles.

Si eres una persona con un script, no lo necesitas. Empieza a compensar cuando hay más de un consumidor.

## La configuración

El fichero `config.yaml` traduce los nombres que piden tus aplicaciones a modelos concretos:

```yaml
model_list:
  - model_name: nube
    litellm_params:
      model: anthropic/claude-sonnet-5
      api_key: os.environ/ANTHROPIC_API_KEY

  - model_name: local
    litellm_params:
      model: ollama/llama3
      api_base: http://ollama:11434

general_settings:
  master_key: os.environ/LITELLM_MASTER_KEY
  database_url: os.environ/DATABASE_URL
```

Tu código pide `nube` o `local`. El día que cambies de proveedor, cambias dos líneas aquí y las aplicaciones no se enteran.

La `master_key` es la llave de administración: con ella se crean claves y se cambian presupuestos. No la escribas en el fichero ni se la des a ninguna aplicación. Y la base de datos, un Postgres, no es opcional para lo que buscamos, porque sin ella no hay claves por equipo ni histórico de gasto.

## Antes de arrancarlo: la versión

Este proxy guarda juntas todas tus claves, así que es un objetivo goloso. El 18 de diciembre de 2026 se publicaron [varios avisos de seguridad](https://github.com/BerriAI/litellm/security/advisories), dos de ellos críticos: uno permitía hacerse con la administración sin tener ninguna clave. Usa la 1.114.1 o posterior. En marzo, además, dos versiones de PyPI (1.82.7 y 1.82.8) [salieron comprometidas](https://docs.litellm.ai/blog/security-update-march-2026).

Fija la etiqueta de la imagen en lugar de usar `latest`, y suscríbete a los avisos del repositorio.

```bash
docker run --rm -p 127.0.0.1:4000:4000 \
  -e LITELLM_MASTER_KEY -e DATABASE_URL -e ANTHROPIC_API_KEY \
  -v "$(pwd)/config.yaml:/app/config.yaml" \
  docker.litellm.ai/berriai/litellm:v1.115.1 \
  --config /app/config.yaml
```

La `master_key` tiene que empezar por `sk-`. Genera una larga y aleatoria.

## La clave de un equipo

```bash
curl -X POST http://localhost:4000/key/generate \
  -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
  -H "Content-Type: application/json" \
  -d '{"models": ["nube", "local"], "max_budget": 50, "duration": "30d", "key_alias": "datos"}'
```

La respuesta trae una clave que sirve como si fuera de OpenAI, apuntando a tu proxy. Puede pedir esos dos modelos, caduca a los 30 días y se bloquea al llegar a 50 dólares. Si se filtra, la anulas sin tocar la del proveedor.

Hay un detalle que confunde. El gasto se calcula con una tabla de precios por token, y un modelo en Ollama figura a coste cero: puede usarse sin límite y el presupuesto no se moverá. Si quieres que cuente, ponle [un precio propio](https://docs.litellm.ai/docs/proxy/custom_pricing).

## Si un proveedor se cae

Con dos modelos declarados, el proxy puede pasar al segundo cuando el primero agota los reintentos:

```yaml
router_settings:
  num_retries: 2
  fallbacks: [{"nube": ["local"]}]
```

Es cómodo y tiene letra pequeña: un modelo local pequeño no contesta como uno grande de pago. Actívalo donde una respuesta peor sea mejor que ninguna, y no en tareas en las que alguien vaya a fiarse del resultado sin mirarlo.

Cuando lo lleves a producción con varias réplicas necesitarás también Redis, para que todas cuenten el mismo gasto y los mismos límites. Y ten presente que ahora todas tus llamadas pasan por una sola pieza: si se cae, se cae todo lo de detrás.

La configuración está sacada de la documentación oficial, sin ensayo en un entorno real.

## Para seguir

La [página de LiteLLM en la documentación](https://docs.frikiteam.es/doc/ai/litellm/) cubre el balanceo, la cache, las métricas y el despliegue en Kubernetes. Si el modelo local se te queda corto para varias personas, mira [vLLM](vllm.md).
