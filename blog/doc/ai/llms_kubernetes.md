---
title: "Cambiar de modelo desde Git sin dejar la GPU colgada"
description: "Qué cambia al llevar un servicio de inferencia a Helm y ArgoCD: un chart para todos los modelos, dónde viven los pesos y cómo hacer el relevo."
updated: 2026-12-26
---

El modelo ya responde en el clúster. Lo pusiste con un `kubectl apply` y un par de retoques a mano. Ahora hay que probar otro modelo, y luego un segundo entorno, y a las pocas semanas nadie sabe con qué parámetros está corriendo lo que corre.

La receta habitual es un chart de Helm en Git y [ArgoCD](../cicd/argocd.md) sincronizándolo. Funciona, pero un servicio de inferencia rompe varias costumbres de las aplicaciones web: tarda minutos en arrancar, ocupa una GPU entera y sus ficheros pesan gigas. (Si todavía no tienes un primer despliegue en pie, empieza por [vLLM en Kubernetes](despliegue_kubernetes.md).)

## Un chart, un fichero por modelo

La diferencia entre servir Llama y servir Qwen son valores. Las plantillas no deberían enterarse:

```yaml
# values-qwen.yaml
image:
  repository: vllm/vllm-openai
  tag: "v0.36.0"
model:
  name: "Qwen/Qwen3-8B"
  servedName: "qwen3-8b"
extraArgs:
  - "--max-model-len=8192"
resources:
  limits:
    nvidia.com/gpu: 1
startupProbe:
  periodSeconds: 10
  failureThreshold: 90
```

Fija la etiqueta de la imagen. Con `latest`, el mismo commit puede desplegar cosas distintas en semanas distintas, y Git deja de contar lo que pasa. El margen de arranque va también en los valores porque cada modelo tarda lo suyo.

## Los pesos, fuera del arranque

Descargar el modelo en un `initContainer` es lo primero que se ocurre y lo que antes molesta: cada pod nuevo vuelve a bajarlo entero, así que reiniciar un nodo de madrugada significa esperar la descarga, y que el servicio dependa de que Hugging Face responda.

Con varias réplicas o varios modelos, prefiero un volumen compartido que un `Job` rellena una vez y que los pods solo montan. Tiene que ser `ReadWriteMany` de verdad. Con un disco `ReadWriteOnce`, las réplicas que caigan en otro nodo no podrán montarlo. Con un solo pod y un solo modelo, un volumen normal basta.

Los secretos siguen la misma lógica que en cualquier repositorio de GitOps: el chart referencia un `Secret` por nombre y lo crea [External Secrets o Sealed Secrets](../cybersecurity/secrets_gitops.md). El token de Hugging Face lo necesita quien descarga, así que si descarga el `Job`, el pod que sirve no tiene por qué llevarlo.

## La Application

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: llm-qwen3
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/tu-org/infra-llm.git
    targetRevision: HEAD
    path: charts/inference
    helm:
      valueFiles: [values-qwen.yaml]
  destination:
    server: https://kubernetes.default.svc
    namespace: llm
  syncPolicy:
    automated: { selfHeal: true }
    syncOptions: [CreateNamespace=true]
```

Con `selfHeal`, lo que toques con `kubectl edit` se revierte solo. Es lo que quieres, pero avísalo: en mitad de un incidente, bajar el contexto máximo será un commit. Y si usas un autoescalado, quita `replicas` de la plantilla o [ArgoCD y el HPA se pelearán](https://argo-cd.readthedocs.io/en/stable/user-guide/best_practices/) por el número.

## El relevo de modelo

Editar `model.name` y sincronizar parece un cambio de versión normal. Con `RollingUpdate` el pod nuevo pide otra GPU antes de que el viejo suelte la suya, y si no hay ninguna libre se queda en `Pending`. Con `Recreate` sale bien siempre, a cambio de unos minutos sin servicio.

Si hay una GPU libre, haría otra cosa: tratar el modelo nuevo como un servicio distinto, con su fichero de valores y su `Application`. Los dos conviven. Con un gateway como [LiteLLM](litellm.md) delante, les das el mismo nombre público y [un peso a cada uno](https://docs.litellm.ai/docs/routing), mandas una parte pequeña del tráfico al nuevo y miras latencia y respuestas. Si va mal, se deshace moviendo el peso. Si va bien, borras el viejo y recuperas la tarjeta.

Sin GPU de sobra no hay atajo: avisa del corte, elige la hora y deja `Recreate`.

El chart que describo está a trozos y sin probar en un clúster. Sirve para decidir su forma, no para copiarlo y sincronizar.

## Para seguir

Las plantillas completas, el orden con sync waves y el `ApplicationSet` para varios modelos están en la [página de Helm y ArgoCD de la documentación](https://docs.frikiteam.es/doc/ai/llms_kubernetes/). Los parámetros del motor, en [vLLM](vllm.md).
