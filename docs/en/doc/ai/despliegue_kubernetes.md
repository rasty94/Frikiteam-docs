---
title: "Deploying LLMs at Scale with Kubernetes"
description: "How to deploy and scale LLMs in production on Kubernetes using vLLM, GPUs, autoscaling and latency optimization."
tags: ['ai', 'kubernetes', 'vllm', 'helm', 'high-availability', 'best-practices']
difficulty: advanced
time: 45 minutes
category: Artificial Intelligence
prerequisites: [ollama_basics, model_evaluation, fine_tuning_basico]
updated: 2027-01-01
last_reviewed: 2026-12-26
status: published
estimated_time: 45 minutes
---

# Deploying LLMs at Scale with Kubernetes

A complete guide to deploying and scaling large language models (LLMs) in production using Kubernetes, vLLM and advanced optimization strategies.

## 🎯 Learning Objectives

By the end of this guide you will be able to:

- Deploy LLMs with vLLM on Kubernetes
- Set up auto-scaling driven by GPU metrics
- Apply caching and optimization strategies
- Run several models side by side in production
- Track inference performance and cost

## 📋 Prerequisites

- Working knowledge of Kubernetes
- Hands-on experience with Docker and Helm
- Familiarity with LLMs and vLLM
- A Kubernetes cluster with GPUs (optional, but recommended)

## 🏗️ Deployment Architecture

### Core Components

```mermaid
graph TB
    A[Ingress/Load Balancer] --> B[API Gateway]
    B --> C[vLLM Service 1]
    B --> D[vLLM Service 2]
    B --> E[vLLM Service N]

    C --> F[GPU Node Pool]
    D --> F
    E --> F

    G[Prometheus] --> H[Metrics Server]
    H --> I[HPA Controller]
    I --> C
    I --> D
    I --> E

    J[Model Registry] --> K[Init Container]
    K --> C
```

### Deployment Strategies

1. **Single Model per Pod**: full isolation
2. **Multi-Model per Pod**: better resource utilization
3. **Model Sharding**: splitting large models across nodes
4. **Dynamic Loading**: load models on demand

## 🚀 Basic Deployment with vLLM

### 1. Preparing the Cluster

```bash
# Check which GPUs are available
kubectl get nodes -o json | jq '.items[].status.capacity."nvidia.com/gpu"'

# Install the NVIDIA GPU Operator (if it isn't already installed)
helm repo add nvidia https://helm.ngc.nvidia.com/nvidia
helm repo update
helm install gpu-operator nvidia/gpu-operator \
  --create-namespace \
  --namespace gpu-operator
```

### 2. Creating the Namespace and ConfigMaps

```yaml
# vllm-namespace.yaml
apiVersion: v1
kind: Namespace
metadata:
  name: vllm-system
  labels:
    name: vllm-system
```

```yaml
# vllm-config.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: vllm-config
  namespace: vllm-system
data:
  MODEL_NAME: "Qwen/Qwen3-0.6B"
  MODEL_REVISION: "main"
  DTYPE: "auto"
  MAX_MODEL_LEN: "2048"
  GPU_MEMORY_UTILIZATION: "0.9"
  MAX_NUM_SEQS: "256"
  TENSOR_PARALLEL_SIZE: "1"
```

### 3. Deploying with Helm

```yaml
# vllm-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm-deployment
  namespace: vllm-system
spec:
  replicas: 1
  selector:
    matchLabels:
      app: vllm
  template:
    metadata:
      labels:
        app: vllm
    spec:
      containers:
      - name: vllm
        image: vllm/vllm-openai:v0.36.0
        # vLLM does not read these variables by itself: pass them as arguments
        args:
        - "--model=$(MODEL_NAME)"
        - "--revision=$(MODEL_REVISION)"
        - "--dtype=$(DTYPE)"
        - "--max-model-len=$(MAX_MODEL_LEN)"
        - "--gpu-memory-utilization=$(GPU_MEMORY_UTILIZATION)"
        - "--max-num-seqs=$(MAX_NUM_SEQS)"
        - "--tensor-parallel-size=$(TENSOR_PARALLEL_SIZE)"
        ports:
        - name: http
          containerPort: 8000
        envFrom:
        - configMapRef:
            name: vllm-config
        env:
        - name: VLLM_API_KEY   # create the Secret first (see Secret Management)
          valueFrom:
            secretKeyRef:
              name: vllm-secrets
              key: api-key
        resources:
          limits:
            nvidia.com/gpu: 1
          requests:
            nvidia.com/gpu: 1
        # startupProbe: covers model loading. Until it succeeds,
        # liveness and readiness are not even evaluated.
        # 60 failures x 10s = 10 minutes of headroom to load the weights.
        startupProbe:
          httpGet:
            path: /health
            port: 8000
          failureThreshold: 60
          periodSeconds: 10
        livenessProbe:
          httpGet:
            path: /health
            port: 8000
          periodSeconds: 10
        readinessProbe:
          httpGet:
            path: /health
            port: 8000
          periodSeconds: 5
```

!!! danger "Without `startupProbe` the pod ends up in CrashLoopBackOff"
    A `livenessProbe` with `initialDelaySeconds: 30` declares the container dead after 30 seconds. Loading the weights of a 13B model from disk into the GPU takes **several minutes**, so Kubernetes kills it right before it finishes starting, restarts it, and kills it again: an infinite loop that also burns GPU time on every attempt.

    The `startupProbe` exists precisely for this: while it has not succeeded, the other two probes stay suspended. Tune `failureThreshold` to your model's real load time with room to spare — overshooting is safer than falling short.

### 4. Service and Ingress

```yaml
# vllm-service.yaml
apiVersion: v1
kind: Service
metadata:
  name: vllm-service
  namespace: vllm-system
  labels:
    app: vllm
spec:
  selector:
    app: vllm
  ports:
  - name: http
    port: 80
    targetPort: 8000
  type: ClusterIP
```

!!! warning "ingress-nginx is retired"
    The project [stopped shipping patches in March 2026](https://kubernetes.io/blog/2025/11/11/ingress-nginx-retirement/). For a new cluster, use Gateway API or another controller.

```yaml
# vllm-ingress.yaml
apiVersion: networking.k8s.io/v1
kind: Ingress
metadata:
  name: vllm-ingress
  namespace: vllm-system
spec:
  ingressClassName: nginx
  tls:
  - hosts:
    - vllm.yourdomain.com
    secretName: vllm-tls   # without TLS, the key travels in the clear
  rules:
  - host: vllm.yourdomain.com
    http:
      paths:
      - path: /v1          # never / : see the warning
        pathType: Prefix
        backend:
          service:
            name: vllm-service
            port:
              number: 80
```

!!! danger "Do not publish the root path"
    `VLLM_API_KEY` [only protects `/v1`, `/v2`, `/inference` and `/cohere`](https://docs.vllm.ai/en/stable/usage/security/). With `path: /`, `/invocations` would be open, and it gives the same inference without a key. More in the [vLLM production notes](vllm.md).

## 📊 Auto-Scaling with HPA

### Metrics Configuration

vLLM metrics do not reach the HPA through metrics-server, which only provides CPU and memory. You need Prometheus scraping `/metrics` (the `ServiceMonitor` in [Monitoring and Observability](#monitoring-and-observability)) and [prometheus-adapter](https://github.com/kubernetes-sigs/prometheus-adapter) publishing them in the custom metrics API. vLLM names them `vllm:...`; this rule publishes them as `vllm_...`, which is the name the HPAs use:

```yaml
# prometheus-adapter-values.yaml (chart prometheus-community/prometheus-adapter)
prometheus:
  url: http://prometheus-operated.monitoring.svc  # set it to your Prometheus Service
  port: 9090
rules:
  custom:
  - seriesQuery: '{__name__=~"^vllm:(num_requests_waiting|kv_cache_usage_perc)$",namespace!="",pod!=""}'
    resources:
      overrides:
        namespace: {resource: "namespace"}
        pod: {resource: "pod"}
    name:
      matches: "^vllm:(.*)$"
      as: "vllm_${1}"
    metricsQuery: 'sum(<<.Series>>{<<.LabelMatchers>>}) by (<<.GroupBy>>)'  # with one engine per pod, the sum is its value
```

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm upgrade --install prometheus-adapter prometheus-community/prometheus-adapter \
  -n monitoring -f prometheus-adapter-values.yaml

# Check that the metrics show up
kubectl get --raw /apis/custom.metrics.k8s.io/v1beta1 | grep -o 'pods/vllm_[a-z_]*'
```

### HPA for vLLM

```yaml
# vllm-hpa.yaml
apiVersion: autoscaling/v2
kind: HorizontalPodAutoscaler
metadata:
  name: vllm-hpa
  namespace: vllm-system
spec:
  scaleTargetRef:
    apiVersion: apps/v1
    kind: Deployment
    name: vllm-deployment
  minReplicas: 1
  maxReplicas: 10
  metrics:
  # Primary metric: requests waiting in the scheduler queue.
  # This is what actually reflects the service falling behind.
  - type: Pods
    pods:
      metric:
        name: vllm_num_requests_waiting
      target:
        type: AverageValue
        averageValue: "5"
  # Secondary: KV cache occupancy. Close to 100% means no more
  # concurrent requests fit, however much GPU headroom is left.
  - type: Pods
    pods:
      metric:
        name: vllm_kv_cache_usage_perc
      target:
        type: AverageValue
        averageValue: "900m"   # 0.9 = 90%
  behavior:
    scaleUp:
      # A new pod takes minutes to load the model: scaling aggressively
      # buys nothing and just doubles GPU consumption.
      stabilizationWindowSeconds: 120
    scaleDown:
      stabilizationWindowSeconds: 600
```

!!! warning "Do not scale an inference service by CPU"
    This is the most common mistake when reusing a web application's HPA. During token generation the process is **waiting on the GPU**, not computing: CPU stays low even while the service is saturated and the queue is growing. An HPA on CPU at 70% simply never fires, or fires when it no longer matters.

    The two metrics that do correlate with real saturation are queue length (`vllm:num_requests_waiting`) and KV cache occupancy, which is what actually caps concurrency. Both need [prometheus-adapter](https://github.com/kubernetes-sigs/prometheus-adapter) to be exposed to the HPA. Details on both in [LLM Monitoring](monitoreo_llms.md).

## 🔧 Advanced Optimizations

### 1. Model Caching

Without a volume, every new pod downloads the weights again. A persistent volume mounted as `HF_HOME` means they are downloaded once; add it to the Deployment above with a patch, without changing the image:

```yaml
# vllm-model-cache.yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: vllm-model-cache
  namespace: vllm-system
spec:
  accessModes: ["ReadWriteMany"]  # RWX so that replicas on different nodes can share it (CephFS, NFS...)
  resources:
    requests:
      storage: 20Gi
```

```yaml
# vllm-cache-patch.yaml
spec:
  template:
    spec:
      containers:
      - name: vllm
        env:
        - name: HF_HOME
          value: /models
        volumeMounts:
        - name: model-cache
          mountPath: /models
      volumes:
      - name: model-cache
        persistentVolumeClaim:
          claimName: vllm-model-cache
```

```bash
kubectl apply -f vllm-model-cache.yaml
kubectl patch deployment vllm-deployment -n vllm-system --patch-file vllm-cache-patch.yaml
```

### 2. Multi-Model Deployment

One `vllm serve` serves a single base model and does not read a model list from a ConfigMap. For several, create one Deployment and Service per model and route requests in front with a gateway such as [LiteLLM](litellm.md).

### 3. GPU Memory Optimization

<!-- sin-validar: partial Deployment on purpose: shows only the part that changes -->
```yaml
# vllm-gpu-optimized.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm-gpu-optimized
  namespace: vllm-system
spec:
  template:
    spec:
      containers:
      - name: vllm
        args:
        - "--model=Qwen/Qwen3-0.6B"
        - "--gpu-memory-utilization=0.95"
        - "--max-num-seqs=128"
        - "--max-num-batched-tokens=4096"
        resources:
          limits:
            nvidia.com/gpu: 1
            memory: 32Gi
          requests:
            nvidia.com/gpu: 1
            memory: 16Gi
```

## 📈 Monitoring and Observability

### vLLM Metrics

```yaml
# prometheus-service-monitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: vllm-monitor
  namespace: vllm-system
spec:
  selector:
    matchLabels:
      app: vllm
  endpoints:
  - port: http
    path: /metrics
    interval: 30s
```

### Grafana Dashboard

```json
{
  "dashboard": {
    "title": "vLLM Performance Dashboard",
    "panels": [
      {
        "title": "GPU Utilization",
        "type": "graph",
        "targets": [
          {
            "expr": "DCGM_FI_DEV_GPU_UTIL{namespace=\"vllm-system\"}",
            "legendFormat": "{{pod}}"
          }
        ]
      },
      {
        "title": "Request Latency",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(vllm:e2e_request_latency_seconds_bucket[5m]))",
            "legendFormat": "95th percentile"
          }
        ]
      }
    ]
  }
}
```

## 🔄 Update Strategies

### Rolling Updates

With `maxSurge: 1` the new pod asks for its own GPU: with none free, it stays `Pending`.

<!-- sin-validar: partial Deployment on purpose: shows only the part that changes -->
```yaml
# vllm-deployment-rolling.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm-deployment
  namespace: vllm-system
spec:
  strategy:
    type: RollingUpdate
    rollingUpdate:
      maxSurge: 1
      maxUnavailable: 0
  template:
    # ... rest of the configuration
```

### Blue-Green Deployment

```bash
# blue-green-deployment.sh
#!/bin/bash
set -euo pipefail   # if green does not start, blue is not deleted

# Create the new version (green)
kubectl apply -f vllm-deployment-green.yaml

# Wait until it is ready
kubectl wait --for=condition=available --timeout=900s deployment/vllm-deployment-green -n vllm-system

# Point the service at green
kubectl patch service vllm-service -n vllm-system -p '{"spec":{"selector":{"version":"green"}}}'

# Confirm everything works
# ... tests ...

# Remove blue
kubectl delete deployment vllm-deployment-blue -n vllm-system
```

## 🛡️ Security and Compliance

### Network Policies

```yaml
# vllm-network-policy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: vllm-network-policy
  namespace: vllm-system
spec:
  podSelector:
    matchLabels:
      app: vllm
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: ingress-nginx
    ports:
    - protocol: TCP
      port: 8000
  egress:
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
      podSelector:
        matchLabels:
          k8s-app: kube-dns
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

This policy cuts all egress except DNS: the pod cannot download the model from Hugging Face, so the weights must already be on a volume. It does not let Prometheus in either; add a rule for its namespace.

### Secret Management

!!! danger "base64 is not encryption"
    A Kubernetes `Secret` stores the value in base64, which is **encoding, not encryption**: anyone who can read the YAML decodes it with a single command. A manifest like that is **never** committed to Git.

    For GitOps use SOPS, Sealed Secrets or External Secrets Operator. A comparison of all three is in [Secrets in GitOps](../cybersecurity/secrets_gitops.md).

Object reference (to create it from the command line, not to commit it):

```bash
# Create the Secret without the token ever touching a file in the repo
kubectl create secret generic vllm-secrets \
  --namespace vllm-system \
  --from-literal=huggingface-token="$HF_TOKEN" \
  --from-literal=api-key="$VLLM_API_KEY"
```

```yaml
# How the Deployment consumes it: by reference, without exposing the value
env:
  - name: HF_TOKEN
    valueFrom:
      secretKeyRef:
        name: vllm-secrets
        key: huggingface-token
```

## 📊 Cost Optimization

### Spot and Preemptible Instances

<!-- sin-validar: partial Deployment on purpose: shows only the part that changes -->
```yaml
# spot-deployment.yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: vllm-spot
  namespace: vllm-system
spec:
  template:
    spec:
      tolerations:
      - key: "cloud.google.com/gke-spot"
        operator: "Equal"
        value: "true"
        effect: "NoSchedule"
      nodeSelector:
        cloud.google.com/gke-spot: "true"
      # ... rest of the configuration
```

## 🔍 Troubleshooting

### Common Problems

1. **Out of Memory (OOM)**:
   ```bash
   # Check the logs
   kubectl logs -f deployment/vllm-deployment -n vllm-system

   # Tune the configuration
   kubectl edit configmap vllm-config -n vllm-system
   kubectl rollout restart deployment/vllm-deployment -n vllm-system
   ```

2. **GPU Not Available**:
   ```bash
   # Check GPU allocation
   kubectl describe node <node-name>

   # Check GPU operator
   kubectl get pods -n gpu-operator
   ```

3. **Slow Inference**:
   ```bash
   # Check the metrics
   kubectl exec -it deployment/vllm-deployment -n vllm-system -- curl http://localhost:8000/metrics

   # Tune the batch size
   kubectl edit configmap vllm-config -n vllm-system
   kubectl rollout restart deployment/vllm-deployment -n vllm-system
   ```

## 🎯 Best Practices

### Performance
- Use A100/H100 GPUs for the best throughput
- Set `tensor_parallel_size` when running on multiple GPUs
- Cache models ahead of time
- Keep an eye on metrics continuously

### Reliability
- Define meaningful health checks
- Use rolling updates for zero-downtime releases
- Set resource limits and requests
- Add circuit breakers

### Security
- Store API tokens in secrets
- Enforce network policies
- Audit access logs
- Keep models up to date

### Cost Management
- Use spot instances wherever it makes sense
- Implement smart auto-scaling
- Track costs in real time
- Squeeze the most out of every GPU

## References

- [vLLM Documentation](https://docs.vllm.ai/en/stable/)
- [Kubernetes GPU Guide](https://kubernetes.io/docs/tasks/manage-gpus/scheduling-gpus/)
- [NVIDIA GPU Operator](https://docs.nvidia.com/datacenter/cloud-native/gpu-operator/)
- [Prometheus Metrics](https://prometheus.io/docs/)
- [prometheus-adapter](https://github.com/kubernetes-sigs/prometheus-adapter)
- [LLMs on Kubernetes with Helm and ArgoCD](llms_kubernetes.md)

## 🤝 Contributing

This guide is part of the Frikiteam Docs project. If you spot an error or want to contribute improvements:

1. Fork the repository
2. Create a branch for your feature
3. Open a Pull Request

Thanks for helping grow shared knowledge!
