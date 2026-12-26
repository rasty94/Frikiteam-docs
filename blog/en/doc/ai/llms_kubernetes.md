---
title: "Swapping models from Git without leaving the GPU stuck"
description: "What changes when you take an inference service to Helm and ArgoCD: one chart for every model, where the weights live and how to hand over."
updated: 2026-12-26
---

The model already answers in the cluster. You put it there with a `kubectl apply` and a couple of manual tweaks. Now another model has to be tried, then a second environment, and a few weeks later nobody knows which parameters the running thing is running with.

The usual recipe is a Helm chart in Git and [ArgoCD](../cicd/argocd.md) syncing it. It works, but an inference service breaks several habits from web applications: it takes minutes to start, occupies a whole GPU and its files weigh gigabytes. (If you do not have a first deployment standing yet, start with [vLLM on Kubernetes](despliegue_kubernetes.md).)

## One chart, one file per model

The difference between serving Llama and serving Qwen is values. The templates should not notice:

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

Pin the image tag. With `latest`, the same commit can deploy different things in different weeks, and Git stops telling you what happens. The startup budget also goes in the values because each model takes its own time.

## Weights, out of the startup path

Downloading the model in an `initContainer` is the first idea and the first to hurt: every new pod downloads it all again, so a node rebooting at night means waiting for the download, and the service depends on Hugging Face answering.

With several replicas or several models, I prefer a shared volume that a `Job` fills once and the pods only mount. It has to be true `ReadWriteMany`. With a `ReadWriteOnce` disk, replicas landing on another node will not be able to mount it. With one pod and one model, an ordinary volume is enough.

Secrets follow the same logic as in any GitOps repository: the chart refers to a `Secret` by name and [External Secrets or Sealed Secrets](../cybersecurity/secrets_gitops.md) creates it. The Hugging Face token is needed by whoever downloads, so if the `Job` does the downloading, the serving pod has no reason to carry it.

## The Application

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

With `selfHeal`, whatever you change with `kubectl edit` is reverted on its own. That is what you want, but tell people: in the middle of an incident, lowering the maximum context will be a commit. And if you use autoscaling, take `replicas` out of the template or [ArgoCD and the HPA will fight](https://argo-cd.readthedocs.io/en/stable/user-guide/best_practices/) over the number.

## Handing over to a new model

Editing `model.name` and syncing looks like an ordinary version bump. With `RollingUpdate` the new pod asks for another GPU before the old one lets go of its own, and if none is free it stays `Pending`. With `Recreate` it always works, at the cost of a few minutes without service.

With a free GPU I would do something else: treat the new model as a separate service, with its own values file and its own `Application`. Both live side by side. With a gateway such as [LiteLLM](litellm.md) in front, you give them the same public name and [a weight each](https://docs.litellm.ai/docs/routing), send a small share of traffic to the new one and watch latency and answers. If it goes badly, you undo it by moving the weight. If it goes well, you delete the old one and get the card back.

With no spare GPU there is no shortcut: announce the outage, pick the hour and keep `Recreate`.

The chart described here comes in pieces and has not been tried on a cluster. Use it to decide its shape, not to copy and sync.

## Where to go next

The full templates, the ordering with sync waves and the `ApplicationSet` for several models are on the [Helm and ArgoCD page of the documentation](https://docs.frikiteam.es/en/doc/ai/llms_kubernetes/). Engine parameters are in [vLLM](vllm.md).
