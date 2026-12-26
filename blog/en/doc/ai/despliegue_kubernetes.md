---
title: "Your first vLLM on Kubernetes, and why it keeps restarting"
description: "The minimum manifests to serve a model on a GPU cluster, the probes that stop the restart loop and the signal for adding replicas."
updated: 2026-12-26
---

You deploy an inference server like any other application and the pod goes into `CrashLoopBackOff`. There is no error in the logs: the model was happily loading when someone killed it. And round again.

That someone is Kubernetes. A medium-sized model can take minutes to reach GPU memory, and a `livenessProbe` with the usual timings for a web app declares the container dead long before.

## What the cluster needs

The nodes have to advertise their GPUs. The [NVIDIA GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/latest/getting-started.html) takes care of that. If this command does not return a number on some node, fix that before going on:

```bash
kubectl get nodes -o json | jq '.items[].status.capacity."nvidia.com/gpu"'
```

## The Deployment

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

The piece that breaks the loop is `startupProbe`. Until it has passed once, the other two probes do not run. Here it allows ten minutes (60 attempts every 10 seconds) to load. Measure how long yours takes and leave twice that.

The `Recreate` strategy is deliberate too. A normal update brings up the new pod before killing the old one, and the new one asks for another GPU. If none is free, it stays `Pending` and the rollout does not move. With `Recreate` there is an outage while it loads, but it finishes.

Note that the model goes in `args`. The image does not read variables such as `MODEL_NAME` from a ConfigMap on its own, so a manifest that only defines them starts without the model you thought.

Save it as `vllm.yaml` and check that it answers without exposing anything:

```bash
kubectl apply -f vllm.yaml
kubectl rollout status deployment/vllm --timeout=15m
kubectl port-forward service/vllm 8000:80
```

## Before opening it to others

As it stands, the weights are downloaded every time the pod is recreated. For testing it does not matter. For real use, mount a persistent volume on `/root/.cache/huggingface`, and add an in-memory `emptyDir` on `/dev/shm` if you split the model across several GPUs.

It has no authentication either. Add `VLLM_API_KEY` from a Secret and remember that [it does not cover every route](https://docs.vllm.ai/en/stable/usage/security/). If you are going to publish it with an Ingress, bear in mind that [ingress-nginx stopped receiving patches in March 2026](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/).

## When to add a replica

The reflex is CPU autoscaling, and it does not work. The GPU does the work: the CPU can be nearly idle with the queue full. What shows you cannot keep up is `vllm:num_requests_waiting`, in `/metrics`, which together with `vllm:kv_cache_usage_perc` tells you whether people are waiting because there is no memory left.

To scale on that you need Prometheus and [prometheus-adapter](https://github.com/kubernetes-sigs/prometheus-adapter). Before setting it up, consider that a new replica needs a free GPU and several minutes of loading. It can follow the morning ramp, not a thirty-second spike. If the load is steady, two fixed replicas are simpler.

The manifest is a starting point that has not been tried on a cluster, so rehearse it where a mistake bothers nobody.

## Where to go next

Once it works and you want it to live in Git, with one file per model, continue with [LLMs with Helm and ArgoCD](llms_kubernetes.md). Memory parameters are in [vLLM](vllm.md), and the network, metrics and update manifests in the [deployment page of the documentation](https://docs.frikiteam.es/en/doc/ai/despliegue_kubernetes/).
