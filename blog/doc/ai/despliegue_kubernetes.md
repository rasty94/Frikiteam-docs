---
title: "Tu primer vLLM en Kubernetes, y por qué se reinicia sin parar"
description: "Los manifiestos mínimos para servir un modelo en un clúster con GPU, los probes que evitan el bucle de reinicios y la señal para añadir réplicas."
updated: 2026-12-26
---

Despliegas un servidor de inferencia como cualquier otra aplicación y el pod entra en `CrashLoopBackOff`. En los logs no hay ningún error: el modelo se estaba cargando tan tranquilo cuando alguien lo mató. Y vuelta a empezar.

Ese alguien es Kubernetes. Un modelo de tamaño medio puede tardar minutos en llegar a la memoria de la GPU, y un `livenessProbe` con los tiempos habituales de una web da el contenedor por muerto mucho antes.

## Lo que el clúster necesita

Los nodos tienen que anunciar sus GPU. Se encarga el [NVIDIA GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/getting-started.html). Si este comando no devuelve un número en algún nodo, arregla eso antes de seguir:

```bash
kubectl get nodes -o json | jq '.items[].status.capacity."nvidia.com/gpu"'
```

## El Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm
spec:
  replicas: 1
  strategy:
    type: Recreate
  selector:
    matchLabels: { app: vllm }
  template:
    metadata:
      labels: { app: vllm }
    spec:
      containers:
      - name: vllm
        image: vllm/vllm-openai:v0.36.0
        args: ["--model=Qwen/Qwen3-0.6B", "--max-model-len=8192"]
        ports:
        - { name: http, containerPort: 8000 }
        resources:
          limits: { nvidia.com/gpu: 1 }
        startupProbe:
          httpGet: { path: /health, port: http }
          periodSeconds: 10
          failureThreshold: 60
        readinessProbe:
          httpGet: { path: /health, port: http }
          periodSeconds: 5
        livenessProbe:
          httpGet: { path: /health, port: http }
          periodSeconds: 20
          failureThreshold: 6
---
apiVersion: v1
kind: Service
metadata:
  name: vllm
spec:
  selector: { app: vllm }
  ports:
  - { port: 80, targetPort: http }
```

La pieza que rompe el bucle es `startupProbe`. Mientras no haya pasado una vez, los otros dos probes no se ejecutan. Aquí da diez minutos (60 intentos cada 10 segundos) para cargar. Mide cuánto tarda el tuyo y deja el doble de margen.

La estrategia `Recreate` también va con intención. Una actualización normal levanta el pod nuevo antes de matar el viejo, y el nuevo pide otra GPU. Si no hay ninguna libre, se queda en `Pending` y el despliegue no avanza. Con `Recreate` hay un corte mientras carga, pero termina.

Fíjate en que el modelo va en `args`. La imagen no lee variables como `MODEL_NAME` de un ConfigMap por su cuenta, así que un manifiesto que solo las define arranca sin el modelo que creías.

Guárdalo como `vllm.yaml` y comprueba que responde sin exponer nada:

```bash
kubectl apply -f vllm.yaml
kubectl rollout status deployment/vllm --timeout=15m
kubectl port-forward service/vllm 8000:80
```

## Antes de abrirlo a otros

Tal como está, los pesos se descargan cada vez que el pod se recrea. Para probar da igual. Para usarlo, monta un volumen persistente en `/root/.cache/huggingface`, y súmale un `emptyDir` en memoria sobre `/dev/shm` si repartes el modelo entre varias GPU.

Tampoco tiene autenticación. Añade `VLLM_API_KEY` desde un Secret y recuerda que [no cubre todas las rutas](https://docs.vllm.ai/en/stable/usage/security/). Si vas a publicarlo con un Ingress, ten presente que [ingress-nginx dejó de recibir parches en marzo de 2026](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/).

## Cuándo poner otra réplica

El reflejo es un autoescalado por CPU, y no sirve. Quien trabaja es la GPU: la CPU puede estar casi parada con la cola llena. Lo que refleja que no das abasto es `vllm:num_requests_waiting`, en `/metrics`, que junto a `vllm:kv_cache_usage_perc` te dice si hay gente esperando porque no queda memoria.

Para escalar con eso necesitas Prometheus y [prometheus-adapter](https://github.com/kubernetes-sigs/prometheus-adapter). Antes de montarlo, piensa que una réplica nueva necesita una GPU libre y varios minutos de carga. Sirve para seguir la subida de la mañana, no un pico de treinta segundos. Si la carga es estable, dos réplicas fijas son más sencillas.

El manifiesto es un punto de partida sin probar en un clúster, así que ensáyalo donde un error no moleste a nadie.

## Para seguir

Cuando funcione y quieras que viva en Git, con un fichero por modelo, sigue con [LLMs con Helm y ArgoCD](llms_kubernetes.md). Los parámetros de memoria están en [vLLM](vllm.md), y los manifiestos de red, métricas y actualización, en la [página de despliegue de la documentación](https://docs.frikiteam.es/doc/ai/despliegue_kubernetes/).
