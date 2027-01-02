---
title: "Complete Observability Stack"
description: "Complete guide to implement a modern observability system with Prometheus, Grafana, Loki, Tempo, Jaeger and OpenTelemetry in Kubernetes and cloud environments"
keywords: "observability, prometheus, grafana, loki, tempo, jaeger, opentelemetry, kubernetes, monitoring, alerting"
tags: ['monitoring', 'observability', 'prometheus', 'grafana', 'loki']
updated: 2027-01-02
difficulty: advanced
estimated_time: 81 min
category: Monitoring
status: published
last_reviewed: 2026-12-26
prerequisites: ["Basic Kubernetes knowledge", "Docker familiarity", "Understanding of metrics and logs"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Complete Observability Stack

> Complete guide to implement a modern observability system that includes metrics, logs, traces, alerting and advanced troubleshooting in Kubernetes and cloud-native environments.

## 📋 Summary

This guide covers the complete implementation of a modern observability stack that includes metrics with Prometheus, visualization with Grafana, centralized logs with Loki, distributed tracing with Jaeger/OpenTelemetry, and advanced alerting with Alertmanager. You'll learn from basic installation to production configurations, custom dashboards, and troubleshooting strategies.

## 🎯 Audience

- DevOps/SRE engineers
- Cloud-native system administrators
- Developers who need production monitoring
- Operations teams that require alerting and advanced troubleshooting

## 📚 Prerequisites

- Basic Kubernetes knowledge
- Docker and containers familiarity
- Basic understanding of metrics, logs and tracing
- Working Kubernetes cluster (minikube, k3s, EKS, GKE, AKS, or self-hosted)

## 🏗️ Complete Stack Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│  Applications   │───▶│   OpenTelemetry │───▶│     Jaeger      │
│   (Instrumented)│    │   Collector     │    │  (Tracing)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Prometheus    │    │      Loki       │    │    Grafana      │
│   (Metrics)     │    │    (Logs)       │    │ (Visualization) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 ▼
                   ┌─────────────────┐
                   │  Alertmanager  │
                   │   (Alerting)   │
                   └─────────────────┘
```

### Stack Components

- **Prometheus**: Time-series metrics collection and storage
- **Grafana**: Visualization, dashboards and alerting
- **Loki**: Centralized logs and efficient search
- **Jaeger**: Distributed tracing and latency analysis
- **OpenTelemetry**: Standard for application instrumentation
- **Alertmanager**: Alert management and routing
- **Node Exporter**: Operating system metrics
- **cAdvisor/Kubelet**: Container and Kubernetes metrics

## 🚀 Installation in Kubernetes with Helm

### Prepare the environment

```bash
# Add Helm repositories
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana-community https://grafana-community.github.io/helm-charts
helm repo add jaegertracing https://jaegertracing.github.io/helm-charts
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm repo update

# Create the observability namespace
kubectl create namespace observability
```

### Install complete Prometheus stack

```bash
# Install kube-prometheus-stack (Prometheus + Grafana + Alertmanager)
# Without storageSpec and persistence, data is lost when the pods are recreated
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace observability \
  --set prometheus.prometheusSpec.serviceMonitorSelectorNilUsesHelmValues=false \
  --set prometheus.prometheusSpec.ruleSelectorNilUsesHelmValues=false \
  --set prometheus.prometheusSpec.enableRemoteWriteReceiver=true \
  --set prometheus.prometheusSpec.retention=30d \
  --set prometheus.prometheusSpec.retentionSize="50GB" \
  --set prometheus.prometheusSpec.storageSpec.volumeClaimTemplate.spec.resources.requests.storage=60Gi \
  --set grafana.persistence.enabled=true \
  --wait
```

### Install Loki for Centralized Logs

```yaml
# loki-values.yaml (single replica, for testing)
loki:
  auth_enabled: false
  commonConfig:
    replication_factor: 1
  schemaConfig:
    configs:
      - from: "2024-04-01"
        store: tsdb
        object_store: filesystem
        schema: v13
        index:
          prefix: loki_index_
          period: 24h
  storage:
    type: filesystem
deploymentMode: Monolithic
singleBinary:
  replicas: 1
backend: {replicas: 0}
read: {replicas: 0}
write: {replicas: 0}
# The caches request several GB of RAM by default
chunksCache: {enabled: false}
resultsCache: {enabled: false}
```

```bash
helm install loki grafana-community/loki \
  --namespace observability \
  -f loki-values.yaml \
  --wait
```

!!! warning "`loki-stack` and Promtail are no longer maintained"
    The `loki-stack` chart is deprecated and [Promtail reached end of life on March 2, 2026](https://grafana.com/docs/loki/latest/send-data/promtail/). The Loki chart is now maintained by [grafana-community](https://grafana.com/docs/loki/latest/setup/install/helm/). Loki does not collect logs on its own: for pod logs, deploy [Grafana Alloy](https://grafana.com/docs/alloy/latest/collect/logs-in-kubernetes/), and add Loki as a data source in Grafana (`http://loki-gateway.observability.svc`).

### Install Jaeger for Distributed Tracing

```bash
# Jaeger v2, all in one, traces in memory
helm install jaeger jaegertracing/jaeger \
  --namespace observability \
  --wait
```

!!! warning "Jaeger v1 has reached end of life"
    [Jaeger v1 stopped receiving updates on December 31, 2025](https://www.jaegertracing.io/download/). The current chart installs v2 and warns that it is experimental. Traces kept in memory are lost on restart: to keep them, configure Elasticsearch, OpenSearch or Cassandra.

### Install OpenTelemetry Collector

```yaml
# otel-collector-values.yaml
mode: deployment
image:
  repository: otel/opentelemetry-collector-contrib

config:
  receivers:
    otlp:
      protocols:
        grpc:
          endpoint: 0.0.0.0:4317
        http:
          endpoint: 0.0.0.0:4318

  processors:
    batch:
      timeout: 1s
      send_batch_size: 1024
    memory_limiter:
      check_interval: 1s
      limit_mib: 512
      spike_limit_mib: 128

  exporters:
    otlp_grpc/jaeger:
      endpoint: jaeger:4317
      tls:
        insecure: true
    prometheusremotewrite:
      endpoint: http://prometheus-kube-prometheus-prometheus:9090/api/v1/write
    otlp_http/loki:
      endpoint: http://loki-gateway/otlp

  service:
    pipelines:
      traces:
        receivers: [otlp]
        processors: [memory_limiter, batch]
        exporters: [otlp_grpc/jaeger]
      metrics:
        receivers: [otlp]
        processors: [memory_limiter, batch]
        exporters: [prometheusremotewrite]
      logs:
        receivers: [otlp]
        processors: [memory_limiter, batch]
        exporters: [otlp_http/loki]
```

```bash
helm install opentelemetry-collector open-telemetry/opentelemetry-collector \
  --namespace observability \
  -f otel-collector-values.yaml \
  --wait
```

## 📊 Exposing Services

```bash
# Expose Prometheus
kubectl port-forward -n observability svc/prometheus-kube-prometheus-prometheus 9090:9090

# Expose Grafana
kubectl port-forward -n observability svc/prometheus-grafana 3000:80

# Expose Jaeger UI
kubectl port-forward -n observability svc/jaeger 16686:16686

# Expose Loki (optional)
kubectl port-forward -n observability svc/loki 3100:3100
```

### Initial Access to Grafana

```bash
# Get admin password
kubectl get secret -n observability prometheus-grafana -o jsonpath="{.data.admin-password}" | base64 --decode ; echo

# User: admin
# URL: http://localhost:3000
```

## 🎨 Custom Dashboards in Grafana

### Kubernetes Nodes Dashboard

Import dashboard ID `1860` (Node Exporter Full) or create a custom one:

```json
{
  "dashboard": {
    "title": "Kubernetes Nodes - Custom",
    "tags": ["kubernetes", "nodes", "custom"],
    "panels": [
      {
        "title": "CPU Usage by Node",
        "type": "bargauge",
        "targets": [
          {
            "expr": "100 - (avg by (instance) (irate(node_cpu_seconds_total{mode=\"idle\"}[5m])) * 100)",
            "legendFormat": "{{instance}}"
          }
        ]
      },
      {
        "title": "Memory Usage by Node",
        "type": "bargauge",
        "targets": [
          {
            "expr": "(1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100",
            "legendFormat": "{{instance}}"
          }
        ]
      },
      {
        "title": "Network I/O",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(node_network_receive_bytes_total[5m])",
            "legendFormat": "RX {{instance}}"
          },
          {
            "expr": "rate(node_network_transmit_bytes_total[5m])",
            "legendFormat": "TX {{instance}}"
          }
        ]
      },
      {
        "title": "Disk I/O",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(node_disk_reads_completed_total[5m])",
            "legendFormat": "Reads {{instance}}"
          },
          {
            "expr": "rate(node_disk_writes_completed_total[5m])",
            "legendFormat": "Writes {{instance}}"
          }
        ]
      }
    ]
  }
}
```

### Pods and Containers Dashboard

```json
{
  "dashboard": {
    "title": "Kubernetes Pods - Custom",
    "tags": ["kubernetes", "pods", "containers"],
    "panels": [
      {
        "title": "Pod CPU Usage",
        "type": "table",
        "targets": [
          {
            "expr": "sum(rate(container_cpu_usage_seconds_total{container!=\"\"}[5m])) by (pod, namespace)",
            "legendFormat": "{{pod}}"
          }
        ],
        "fieldConfig": {
          "overrides": [
            {
              "matcher": { "id": "byName", "options": "Time" },
              "properties": [{ "id": "custom.hidden", "value": true }]
            }
          ]
        }
      },
      {
        "title": "Pod Memory Usage",
        "type": "table",
        "targets": [
          {
            "expr": "sum(container_memory_usage_bytes{container!=\"\"}) by (pod, namespace) / 1024 / 1024",
            "legendFormat": "{{pod}}"
          }
        ]
      },
      {
        "title": "Container Restarts",
        "type": "table",
        "targets": [
          {
            "expr": "kube_pod_container_status_restarts_total",
            "legendFormat": "{{pod}}"
          }
        ]
      }
    ]
  }
}
```

### Ingress and Services Dashboard

```json
{
  "dashboard": {
    "title": "Kubernetes Ingress & Services",
    "tags": ["kubernetes", "ingress", "services"],
    "panels": [
      {
        "title": "HTTP Requests by Ingress",
        "type": "graph",
        "targets": [
          {
            "expr": "sum(rate(nginx_ingress_controller_requests{ingress!=\"\"}[5m])) by (ingress, status)",
            "legendFormat": "{{ingress}} - {{status}}"
          }
        ]
      },
      {
        "title": "Response Time by Ingress",
        "type": "graph",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, rate(nginx_ingress_controller_request_duration_seconds_bucket[5m]))",
            "legendFormat": "p95 {{ingress}}"
          }
        ]
      },
      {
        "title": "Active Connections",
        "type": "singlestat",
        "targets": [
          {
            "expr": "nginx_ingress_controller_nginx_process_connections{state=\"active\"}",
            "legendFormat": "Active"
          }
        ]
      }
    ]
  }
}
```

## 🔍 OpenTelemetry and Distributed Tracing

### Application Instrumentation

#### Python with OpenTelemetry

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

# Configure tracing
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

# Configure OTLP exporter
otlp_exporter = OTLPSpanExporter(
    endpoint="opentelemetry-collector.observability.svc.cluster.local:4317",
    insecure=True
)
span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# Auto-instrumentation for popular frameworks
FlaskInstrumentor().instrument()
RequestsInstrumentor().instrument()

# Manual instrumentation
@app.route('/api/users')
def get_users():
    with tracer.start_as_current_span("get_users") as span:
        span.set_attribute("operation.name", "database_query")
        span.set_attribute("db.table", "users")

        # Your business logic here
        users = db.query("SELECT * FROM users")

        span.set_attribute("db.rows_returned", len(users))
        return jsonify(users)
```

#### JavaScript/Node.js with OpenTelemetry

```javascript
const { NodeSDK } = require('@opentelemetry/sdk-node');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');
const { trace } = require('@opentelemetry/api');

// Auto-instrumentation (before loading express)
const sdk = new NodeSDK({
  traceExporter: new OTLPTraceExporter({
    url: 'http://opentelemetry-collector.observability.svc.cluster.local:4318/v1/traces'
  }),
  instrumentations: [getNodeAutoInstrumentations()]
});
sdk.start();

// Manual instrumentation
app.get('/api/users', (req, res) => {
  const span = trace.getTracer('my-service').startSpan('get_users');
  span.setAttribute('operation.name', 'database_query');

  // Your logic here
  db.query('SELECT * FROM users', (err, results) => {
    span.setAttribute('db.rows_returned', results.length);
    span.end();
    res.json(results);
  });
});
```

#### Java with OpenTelemetry

```java
import io.opentelemetry.api.GlobalOpenTelemetry;
import io.opentelemetry.api.trace.Tracer;
import io.opentelemetry.api.trace.Span;
import io.opentelemetry.context.Scope;

public class MyService {
    private static final Tracer tracer = GlobalOpenTelemetry.getTracer("my-service");

    public void processRequest() {
        Span span = tracer.spanBuilder("process_request").startSpan();

        try (Scope scope = span.makeCurrent()) {
            span.setAttribute("operation.name", "business_logic");

            // Your business logic
            doBusinessLogic();

            span.setAttribute("result", "success");
        } catch (Exception e) {
            span.setAttribute("error", true);
            span.recordException(e);
            throw e;
        } finally {
            span.end();
        }
    }
}
```

### OpenTelemetry Collector Configuration

```yaml
# otel-collector-config.yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

  # Additional receivers for system metrics
  prometheus:
    config:
      scrape_configs:
        - job_name: 'otel-collector'
          static_configs:
            - targets: ['localhost:8888']

processors:
  batch:
    timeout: 1s
    send_batch_size: 1024
  memory_limiter:
    check_interval: 1s
    limit_mib: 512
    spike_limit_mib: 128

  # Processor to add common attributes
  resource:
    attributes:
      - key: service.namespace
        value: "production"
        action: insert
      - key: k8s.cluster.name
        value: "my-cluster"
        action: insert

exporters:
  otlp_grpc/jaeger:
    endpoint: jaeger.observability.svc.cluster.local:4317
    tls:
      insecure: true
  prometheusremotewrite:
    endpoint: http://prometheus-kube-prometheus-prometheus.observability.svc.cluster.local:9090/api/v1/write
  otlp_http/loki:
    endpoint: http://loki-gateway.observability.svc.cluster.local/otlp

service:
  pipelines:
    traces:
      receivers: [otlp]
      processors: [memory_limiter, resource, batch]
      exporters: [otlp_grpc/jaeger]
    metrics:
      receivers: [otlp, prometheus]
      processors: [memory_limiter, resource, batch]
      exporters: [prometheusremotewrite]
    logs:
      receivers: [otlp]
      processors: [memory_limiter, resource, batch]
      exporters: [otlp_http/loki]
```

## 🔔 Advanced Alerting with Alertmanager

### Alerting Rules for Kubernetes

```yaml
# alert-rules.yaml
groups:
- name: kubernetes-apps
  rules:
  - alert: NodeDown
    expr: up{job="node-exporter"} == 0
    for: 5m
    labels:
      severity: critical
      team: infrastructure

  - alert: HighPodRestartRate
    expr: increase(kube_pod_container_status_restarts_total[15m]) > 3
    for: 10m
    labels:
      severity: warning
      team: platform
    annotations:
      summary: "High pod restart rate"
      description: "Pod {{ $labels.pod }} in namespace {{ $labels.namespace }} has restarted {{ $value }} times in the last 15 minutes."

  - alert: PodNotReady
    # Pods of finished Jobs are not ready, and that is normal
    expr: kube_pod_status_ready{condition="false"} == 1 unless on(namespace, pod) kube_pod_status_phase{phase="Succeeded"} == 1
    for: 5m
    labels:
      severity: critical
      team: platform
    annotations:
      summary: "Pod not ready"
      description: "Pod {{ $labels.pod }} in namespace {{ $labels.namespace }} is not ready for 5+ minutes."

  - alert: HighMemoryUsage
    expr: (1 - node_memory_MemAvailable_bytes / node_memory_MemTotal_bytes) * 100 > 90
    for: 5m
    labels:
      severity: warning
      team: infrastructure
    annotations:
      summary: "High memory usage on {{ $labels.instance }}"
      description: "Memory usage is {{ $value }}% on {{ $labels.instance }}."

  - alert: HighCPUUsage
    expr: 100 - (avg by (instance) (irate(node_cpu_seconds_total{mode="idle"}[5m])) * 100) > 85
    for: 5m
    labels:
      severity: warning
      team: infrastructure
    annotations:
      summary: "High CPU usage on {{ $labels.instance }}"
      description: "CPU usage is {{ $value }}% on {{ $labels.instance }}."

- name: application-metrics
  rules:
  - alert: HighErrorRate
    expr: sum by (service) (rate(http_requests_total{status=~"5.."}[5m])) / sum by (service) (rate(http_requests_total[5m])) * 100 > 5
    for: 5m
    labels:
      severity: critical
      team: backend
    annotations:
      summary: "High error rate on {{ $labels.service }}"
      description: "Error rate is {{ $value }}% for service {{ $labels.service }}."

  - alert: SlowResponseTime
    expr: histogram_quantile(0.95, sum by (service, le) (rate(http_request_duration_seconds_bucket[5m]))) > 2
    for: 5m
    labels:
      severity: warning
      team: backend
    annotations:
      summary: "Slow response time on {{ $labels.service }}"
      description: "95th percentile response time is {{ $value }}s for service {{ $labels.service }}."
```

### Advanced Alertmanager Configuration

```yaml
# alertmanager-config.yaml
global:
  smtp_smarthost: 'smtp.gmail.com:587'
  smtp_from: 'alerts@frikiteam.es'
  smtp_auth_username: 'alerts@frikiteam.es'
  smtp_auth_password: 'your-app-password'

# Notification templates
templates:
  - '/etc/alertmanager/templates/*.tmpl'

route:
  group_by: ['alertname', 'team']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'default'
  routes:
  - match:
      severity: critical
    receiver: 'critical-alerts'
    continue: true
  - match:
      team: platform
    receiver: 'platform-team'
  - match:
      team: infrastructure
    receiver: 'infra-team'
  - match:
      team: backend
    receiver: 'backend-team'

receivers:
- name: 'default'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/YOUR/SLACK/WEBHOOK'
    channel: '#alerts'
    title: '{{ .GroupLabels.alertname }}'
    text: '{{ .CommonAnnotations.description }}'
    color: '{{ if eq .Status "firing" }}danger{{ else }}good{{ end }}'

- name: 'critical-alerts'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/YOUR/CRITICAL/WEBHOOK'
    channel: '#critical-alerts'
    title: '🚨 CRITICAL: {{ .GroupLabels.alertname }}'
    text: '{{ .CommonAnnotations.description }}'
    color: 'danger'
  pagerduty_configs:
  - service_key: 'your-pagerduty-integration-key'

- name: 'platform-team'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/PLATFORM/WEBHOOK'
    channel: '#platform-alerts'

- name: 'infra-team'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/INFRA/WEBHOOK'
    channel: '#infra-alerts'
  email_configs:
  - to: 'infra@frikiteam.es'
    headers:
      Subject: 'Infrastructure Alert: {{ .GroupLabels.alertname }}'
    text: '{{ .CommonAnnotations.description }}'

- name: 'backend-team'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/BACKEND/WEBHOOK'
    channel: '#backend-alerts'
  email_configs:
  - to: 'backend@frikiteam.es'

# Inhibitions to avoid duplicate alerts
inhibit_rules:
  - source_matchers:
      - alertname = NodeDown
    target_matchers:
      - alertname =~ "HighMemoryUsage|HighCPUUsage"
    equal: ['instance']
```

## 💾 Storage Monitoring (Ceph, Pure Storage, NetApp)

### Ceph Metrics

```yaml
# ceph-exporter-service-monitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: ceph-mgr
  namespace: observability
spec:
  selector:
    matchLabels:
      app: ceph-mgr
  endpoints:
  - port: metrics
    path: /metrics
    interval: 30s
    scrapeTimeout: 10s
```

#### Ceph Dashboard in Grafana

```json
{
  "dashboard": {
    "title": "Ceph Cluster Overview",
    "tags": ["ceph", "storage"],
    "panels": [
      {
        "title": "Cluster Health",
        "type": "stat",
        "targets": [
          {
            "expr": "ceph_health_status",
            "legendFormat": "Health"
          }
        ]
      },
      {
        "title": "OSD Usage",
        "type": "bargauge",
        "targets": [
          {
            "expr": "ceph_osd_stat_bytes_used / ceph_osd_stat_bytes",
            "legendFormat": "{{ceph_daemon}}"
          }
        ]
      },
      {
        "title": "Pool Usage",
        "type": "table",
        "targets": [
          {
            "expr": "ceph_pool_percent_used * 100 * on(pool_id) group_left(name) ceph_pool_metadata",
            "legendFormat": "{{name}}"
          }
        ]
      },
      {
        "title": "IOPS by Pool",
        "type": "graph",
        "targets": [
          {
            "expr": "(rate(ceph_pool_rd[5m]) + rate(ceph_pool_wr[5m])) * on(pool_id) group_left(name) ceph_pool_metadata",
            "legendFormat": "{{name}}"
          }
        ]
      }
    ]
  }
}
```

### Pure Storage Metrics

```yaml
# pure-storage-servicemonitor.yaml
apiVersion: monitoring.coreos.com/v1
kind: ServiceMonitor
metadata:
  name: pure-storage-exporter
  namespace: observability
spec:
  selector:
    matchLabels:
      app: pure-storage-exporter
  endpoints:
  - port: metrics
    interval: 60s
```

### NetApp Metrics

```promql
# NetApp Harvest metrics (https://netapp.github.io/harvest/)
# Usage per volume (%)
volume_size_used_percent

# IOPS per LUN (Harvest already reports them per second)
lun_read_ops + lun_write_ops

# Latency in microseconds
lun_avg_read_latency
lun_avg_write_latency
```

## 🌐 Networking Monitoring

### Basic Network Metrics

```promql
# Bandwidth per interface
rate(node_network_receive_bytes_total[5m]) * 8 / 1000000

# Network latency (if you have blackbox exporter)
probe_duration_seconds

# Network errors
rate(node_network_receive_errs_total[5m])
rate(node_network_transmit_errs_total[5m])

# TCP connections
node_netstat_Tcp_CurrEstab
node_netstat_Tcp_ActiveOpens
```

### Networking Dashboard

```json
{
  "dashboard": {
    "title": "Network Monitoring",
    "tags": ["networking", "infrastructure"],
    "panels": [
      {
        "title": "Network Traffic by Interface",
        "type": "graph",
        "targets": [
          {
            "expr": "rate(node_network_receive_bytes_total[5m]) * 8 / 1000000",
            "legendFormat": "RX {{device}}"
          },
          {
            "expr": "rate(node_network_transmit_bytes_total[5m]) * 8 / 1000000",
            "legendFormat": "TX {{device}}"
          }
        ]
      },
      {
        "title": "Network Errors",
        "type": "table",
        "targets": [
          {
            "expr": "rate(node_network_receive_errs_total[5m])",
            "legendFormat": "RX Errors {{device}}"
          },
          {
            "expr": "rate(node_network_transmit_errs_total[5m])",
            "legendFormat": "TX Errors {{device}}"
          }
        ]
      },
      {
        "title": "TCP Connections",
        "type": "singlestat",
        "targets": [
          {
            "expr": "node_netstat_Tcp_CurrEstab",
            "legendFormat": "Established"
          }
        ]
      }
    ]
  }
}
```

## 🔧 Troubleshooting with Jaeger

### Jaeger Configuration for Production

The `values` of the Jaeger v1 chart (with separate `collector`, `query` and `sampling`) do not work with the current v2 chart, which is configured through `userconfig`, a Collector-style configuration file. See [deploying on Kubernetes](https://www.jaegertracing.io/docs/latest/deployment/kubernetes/).

### Trace Analysis in Jaeger

```bash
# Search traces by service
curl -G "http://jaeger:16686/api/traces" \
  --data-urlencode "service=my-service" \
  --data-urlencode "limit=20"

# Search traces with errors
curl -G "http://jaeger:16686/api/traces" \
  --data-urlencode "service=my-service" \
  --data-urlencode "tags={\"error\":\"true\"}"

# Search traces by duration
curl -G "http://jaeger:16686/api/traces" \
  --data-urlencode "service=my-service" \
  --data-urlencode "maxDuration=5s"
```

### TraceQL Queries in Grafana

TraceQL is the Grafana Tempo query language, not Jaeger: these queries only work if you store traces in Tempo.

```traceql
# Slow traces
{ duration > 5s }

# Traces with errors
{ status = error }

# Traces by service and operation
{ resource.service.name = "my-service" && name = "http_request" }

# Traces with specific tags
{ resource.service.name = "api-gateway" && span.http.status_code = 500 }
```

## 🚀 Production Configuration

### High Availability

```yaml
# prometheus-ha-values.yaml
prometheus:
  prometheusSpec:
    replicas: 2
    retention: 90d
    retentionSize: "200GB"
    storageSpec:
      volumeClaimTemplate:
        spec:
          storageClassName: fast-ssd
          accessModes: ["ReadWriteOnce"]
          resources:
            requests:
              storage: 100Gi
    securityContext:
      runAsUser: 65534
      runAsNonRoot: true
      runAsGroup: 65534
      fsGroup: 65534

alertmanager:
  alertmanagerSpec:
    replicas: 2
    storage:
      volumeClaimTemplate:
        spec:
          storageClassName: fast-ssd
          accessModes: ["ReadWriteOnce"]
          resources:
            requests:
              storage: 10Gi
```

### Backup and Recovery

```bash
# Grafana backup (better with no changes in progress)
kubectl exec -n observability deploy/prometheus-grafana -c grafana -- \
  tar czf - -C /var/lib/grafana . > grafana-backup.tar.gz
```

Copying live Prometheus or Loki data with `tar` does not guarantee a consistent copy: use volume snapshots (CSI or [Velero](../backups/kubernetes_backup.md)).

## 📊 SLOs and SLIs

### SLO Definition

```yaml
# slos.yaml
- name: api-availability
  objective: 99.9
  sli:
    events:
      good:
        metric: http_requests_total{status!~"5.."}
      total:
        metric: http_requests_total

- name: api-latency
  objective: 99
  sli:
    events:
      good:
        metric: http_request_duration_seconds_bucket{le="0.1"}
      total:
        metric: http_request_duration_seconds_count
```

### SLO Dashboard

```json
{
  "dashboard": {
    "title": "Service Level Objectives",
    "tags": ["slo", "reliability"],
    "panels": [
      {
        "title": "API Availability",
        "type": "stat",
        "targets": [
          {
            "expr": "1 - (sum(rate(http_requests_total{status=~\"5..\"}[30d])) / sum(rate(http_requests_total[30d])))",
            "legendFormat": "Availability"
          }
        ]
      },
      {
        "title": "API Latency p95",
        "type": "stat",
        "targets": [
          {
            "expr": "histogram_quantile(0.95, sum by (le) (rate(http_request_duration_seconds_bucket[30d])))",
            "legendFormat": "p95 Latency"
          }
        ]
      }
    ]
  }
}
```

## 🛠️ Useful Commands

```bash
# Check component status
kubectl get pods -n observability
kubectl get svc -n observability

# Troubleshooting logs
kubectl logs -n observability -l app.kubernetes.io/name=prometheus --tail=100
kubectl logs -n observability -l app.kubernetes.io/name=grafana --tail=100

# Restart components
kubectl rollout restart deployment/prometheus-grafana -n observability
kubectl rollout restart statefulset/prometheus-prometheus-kube-prometheus-prometheus -n observability

# Active alerts
kubectl port-forward -n observability svc/prometheus-kube-prometheus-alertmanager 9093:9093
# Luego: http://localhost:9093

# Configuration backup
kubectl get configmap -n observability -o yaml > observability-configs.yaml

# Prometheus metrics
kubectl port-forward -n observability svc/prometheus-kube-prometheus-prometheus 9090:9090
# Then: http://localhost:9090

# Direct queries to Loki
kubectl port-forward -n observability svc/loki 3100:3100
curl -G "http://localhost:3100/loki/api/v1/query_range" --data-urlencode 'query={namespace="default"}'

# View traces in Jaeger
kubectl port-forward -n observability svc/jaeger 16686:16686
# Then: http://localhost:16686

# Resource monitoring
kubectl top nodes
kubectl top pods -n observability

# View Kubernetes events
kubectl get events -n observability --sort-by=.metadata.creationTimestamp

# Debug ServiceMonitors
kubectl get servicemonitor -n observability
kubectl describe servicemonitor prometheus-kube-prometheus -n observability
```

## References

### Official Documentation
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Loki Documentation](https://grafana.com/docs/loki/)
- [Jaeger Documentation](https://www.jaegertracing.io/docs/)
- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [Alertmanager Documentation](https://prometheus.io/docs/alerting/latest/alertmanager/)

### Dashboards and Configurations
- [Grafana Dashboards Gallery](https://grafana.com/grafana/dashboards/)
- [Awesome Prometheus Alerts](https://samber.github.io/awesome-prometheus-alerts/)
- [Prometheus Monitoring Mixins](https://monitoring.mixins.dev/)

### Community and Support
- [Prometheus Community](https://prometheus.io/community/)
- [Grafana Community](https://community.grafana.com/)
- [Kubernetes Slack (#monitoring)](https://slack.k8s.io/)

### Books and Courses
- [Prometheus: Up & Running](https://www.oreilly.com/library/view/prometheus-up/9781492034131/)
- [Monitoring Kubernetes](https://www.oreilly.com/library/view/monitoring-kubernetes/9781492052685/)
- [Distributed Tracing in Practice](https://www.oreilly.com/library/view/distributed-tracing-in/9781492056638/)
- [Zabbix 8.0 LTS: server and network monitoring](zabbix.md)
- [Observability: Centralized Logging with Wazuh](wazuh_logs.md)
- [Monitoring with Uptime Kuma](uptime_kuma.md)
- [Nagios Core: classic monitoring with plugins](nagios.md)

## ✅ Complete Implementation Checklist

### Base Installation
- [ ] `observability` namespace created
- [ ] Prometheus installed with Helm
- [ ] Grafana installed with Helm
- [ ] Loki installed with Helm
- [ ] Jaeger installed with Helm
- [ ] OpenTelemetry Collector configured

### Configuration
- [ ] Services exposed correctly
- [ ] Data sources configured in Grafana
- [ ] Alerting rules defined
- [ ] Basic dashboards imported

### Advanced Monitoring
- [ ] Custom dashboards for Kubernetes
- [ ] OpenTelemetry instrumentation in applications
- [ ] Alerting with per-team routing
- [ ] Storage monitoring (Ceph/Pure/NetApp)
- [ ] Networking monitoring
- [ ] SLOs and SLIs defined

### Production
- [ ] High availability configured
- [ ] Data persistence enabled
- [ ] Automated backups configured
- [ ] Security (TLS, RBAC) implemented
- [ ] Data retention optimized
- [ ] Cost monitoring enabled

### Troubleshooting
- [ ] Runbooks documented
- [ ] Alerts with sufficient context
- [ ] Distributed tracing operational
- [ ] Centralized logs working
- [ ] Performance metrics collected
