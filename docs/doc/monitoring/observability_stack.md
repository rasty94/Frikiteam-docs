---
title: "Stack Completo de Observabilidad"
description: "Guía completa para implementar un sistema de observabilidad moderno con Prometheus, Grafana, Loki, Tempo, Jaeger y OpenTelemetry en entornos Kubernetes y cloud"
keywords: "observability, prometheus, grafana, loki, tempo, jaeger, opentelemetry, kubernetes, monitoring, alerting"
tags: ['monitoring', 'observability', 'prometheus', 'grafana', 'loki']
updated: 2027-01-02
difficulty: advanced
estimated_time: 81 min
category: Monitoreo
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conocimientos básicos de Kubernetes", "Familiaridad con Docker", "Entendimiento de métricas y logs"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Stack Completo de Observabilidad

> Guía completa para implementar un sistema de observabilidad moderno que incluye métricas, logs, traces, alerting y troubleshooting avanzado en entornos Kubernetes y cloud-native.

## 📋 Resumen

Esta guía cubre la implementación completa de un stack de observabilidad moderno que incluye métricas con Prometheus, visualización con Grafana, logs centralizados con Loki, tracing distribuido con Jaeger/OpenTelemetry, y alerting avanzado con Alertmanager. Aprenderás desde la instalación básica hasta configuraciones de producción, dashboards personalizados, y estrategias de troubleshooting.

## 🎯 Audiencia

- DevOps/SRE engineers
- Administradores de sistemas cloud-native
- Desarrolladores que necesitan monitoreo en producción
- Equipos de operaciones que requieren alerting y troubleshooting avanzado

## 📚 Prerrequisitos

- Conocimientos básicos de Kubernetes
- Familiaridad con Docker y contenedores
- Entendimiento básico de métricas, logs y tracing
- Cluster Kubernetes funcionando (minikube, k3s, EKS, GKE, AKS, o self-hosted)

## 🏗️ Arquitectura Completa del Stack

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Aplicaciones  │───▶│   OpenTelemetry │───▶│     Jaeger      │
│   (Instrumented)│    │   Collector     │    │  (Tracing)      │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         ▼                       ▼                       ▼
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Prometheus    │    │      Loki       │    │    Grafana      │
│   (Métricas)    │    │    (Logs)       │    │ (Visualización) │
└─────────────────┘    └─────────────────┘    └─────────────────┘
         │                       │                       │
         └───────────────────────┼───────────────────────┘
                                 ▼
                   ┌─────────────────┐
                   │  Alertmanager  │
                   │   (Alerting)   │
                   └─────────────────┘
```

### Componentes del Stack

- **Prometheus**: Recolección y almacenamiento de métricas time-series
- **Grafana**: Visualización, dashboards y alerting
- **Loki**: Logs centralizados y búsqueda eficiente
- **Jaeger**: Tracing distribuido y análisis de latencia
- **OpenTelemetry**: Estándar para instrumentación de aplicaciones
- **Alertmanager**: Gestión y enrutamiento de alertas
- **Node Exporter**: Métricas del sistema operativo
- **cAdvisor/Kubelet**: Métricas de contenedores y Kubernetes

## 🚀 Instalación en Kubernetes con Helm

### Preparar el entorno

```bash
# Añadir repositorios de Helm
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo add grafana-community https://grafana-community.github.io/helm-charts
helm repo add jaegertracing https://jaegertracing.github.io/helm-charts
helm repo add open-telemetry https://open-telemetry.github.io/opentelemetry-helm-charts
helm repo update

# Crear namespace para observabilidad
kubectl create namespace observability
```

### Instalar Prometheus Stack completo

```bash
# Instalar kube-prometheus-stack (Prometheus + Grafana + Alertmanager)
# Sin storageSpec ni persistence, los datos se pierden al recrear los pods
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

### Instalar Loki para logs centralizados

```yaml
# loki-values.yaml (una sola réplica, para pruebas)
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
# Las cachés piden varios GB de RAM por defecto
chunksCache: {enabled: false}
resultsCache: {enabled: false}
```

```bash
helm install loki grafana-community/loki \
  --namespace observability \
  -f loki-values.yaml \
  --wait
```

!!! warning "`loki-stack` y Promtail ya no se mantienen"
    El chart `loki-stack` está obsoleto y [Promtail llegó a su fin de vida el 2 de marzo de 2026](https://grafana.com/docs/loki/latest/send-data/promtail/). El chart de Loki lo mantiene ahora [grafana-community](https://grafana.com/docs/loki/latest/setup/install/helm/). Loki no recoge logs por sí solo: para los de los pods, despliega [Grafana Alloy](https://grafana.com/docs/alloy/latest/collect/logs-in-kubernetes/), y añade Loki como fuente de datos en Grafana (`http://loki-gateway.observability.svc`).

### Instalar Jaeger para tracing distribuido

```bash
# Jaeger v2, todo en uno, trazas en memoria
helm install jaeger jaegertracing/jaeger \
  --namespace observability \
  --wait
```

!!! warning "Jaeger v1 llegó a su fin de vida"
    [Jaeger v1 dejó de actualizarse el 31/12/2025](https://www.jaegertracing.io/download/). El chart actual instala la v2 y avisa de que es experimental. En memoria las trazas se pierden al reiniciar: para conservarlas, configura Elasticsearch, OpenSearch o Cassandra.

### Instalar OpenTelemetry Collector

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

## 📊 Exposición de Servicios

```bash
# Exponer Prometheus
kubectl port-forward -n observability svc/prometheus-kube-prometheus-prometheus 9090:9090

# Exponer Grafana
kubectl port-forward -n observability svc/prometheus-grafana 3000:80

# Exponer Jaeger UI
kubectl port-forward -n observability svc/jaeger 16686:16686

# Exponer Loki (opcional)
kubectl port-forward -n observability svc/loki 3100:3100
```

### Acceso inicial a Grafana

```bash
# Obtener contraseña de admin
kubectl get secret -n observability prometheus-grafana -o jsonpath="{.data.admin-password}" | base64 --decode ; echo

# Usuario: admin
# URL: http://localhost:3000
```

## 🎨 Dashboards Personalizados en Grafana

### Dashboard de Nodes de Kubernetes

Importa el dashboard ID `1860` (Node Exporter Full) o crea uno personalizado:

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

### Dashboard de Pods y Contenedores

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

### Dashboard de Ingress y Services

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

## 🔍 OpenTelemetry y Tracing Distribuido

### Instrumentación de Aplicaciones

#### Python con OpenTelemetry

```python
from opentelemetry import trace
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from opentelemetry.exporter.otlp.proto.grpc.trace_exporter import OTLPSpanExporter
from opentelemetry.instrumentation.flask import FlaskInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

# Configurar tracing
trace.set_tracer_provider(TracerProvider())
tracer = trace.get_tracer(__name__)

# Configurar exportador OTLP
otlp_exporter = OTLPSpanExporter(
    endpoint="opentelemetry-collector.observability.svc.cluster.local:4317",
    insecure=True
)
span_processor = BatchSpanProcessor(otlp_exporter)
trace.get_tracer_provider().add_span_processor(span_processor)

# Auto-instrumentación para frameworks populares
FlaskInstrumentor().instrument()
RequestsInstrumentor().instrument()

# Instrumentación manual
@app.route('/api/users')
def get_users():
    with tracer.start_as_current_span("get_users") as span:
        span.set_attribute("operation.name", "database_query")
        span.set_attribute("db.table", "users")

        # Tu lógica de negocio aquí
        users = db.query("SELECT * FROM users")

        span.set_attribute("db.rows_returned", len(users))
        return jsonify(users)
```

#### JavaScript/Node.js con OpenTelemetry

```javascript
const { NodeSDK } = require('@opentelemetry/sdk-node');
const { OTLPTraceExporter } = require('@opentelemetry/exporter-trace-otlp-http');
const { getNodeAutoInstrumentations } = require('@opentelemetry/auto-instrumentations-node');
const { trace } = require('@opentelemetry/api');

// Auto-instrumentación (antes de cargar express)
const sdk = new NodeSDK({
  traceExporter: new OTLPTraceExporter({
    url: 'http://opentelemetry-collector.observability.svc.cluster.local:4318/v1/traces'
  }),
  instrumentations: [getNodeAutoInstrumentations()]
});
sdk.start();

// Instrumentación manual
app.get('/api/users', (req, res) => {
  const span = trace.getTracer('my-service').startSpan('get_users');
  span.setAttribute('operation.name', 'database_query');

  // Tu lógica aquí
  db.query('SELECT * FROM users', (err, results) => {
    span.setAttribute('db.rows_returned', results.length);
    span.end();
    res.json(results);
  });
});
```

#### Java con OpenTelemetry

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

            // Tu lógica de negocio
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

### Configuración del Collector OpenTelemetry

```yaml
# otel-collector-config.yaml
receivers:
  otlp:
    protocols:
      grpc:
        endpoint: 0.0.0.0:4317
      http:
        endpoint: 0.0.0.0:4318

  # Receivers adicionales para métricas del sistema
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

  # Procesador para añadir atributos comunes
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

## 🔔 Alerting Avanzado con Alertmanager

### Reglas de Alerting para Kubernetes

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
    # Los pods de Jobs terminados no están ready, y es normal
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

### Configuración Avanzada de Alertmanager

```yaml
# alertmanager-config.yaml
global:
  smtp_smarthost: 'smtp.gmail.com:587'
  smtp_from: 'alerts@frikiteam.es'
  smtp_auth_username: 'alerts@frikiteam.es'
  smtp_auth_password: 'your-app-password'

# Plantillas de notificaciones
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

# Inhibiciones para evitar alertas duplicadas
inhibit_rules:
  - source_matchers:
      - alertname = NodeDown
    target_matchers:
      - alertname =~ "HighMemoryUsage|HighCPUUsage"
    equal: ['instance']
```

## 💾 Monitoreo de Storage (Ceph, Pure Storage, NetApp)

### Métricas de Ceph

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

#### Dashboard de Ceph en Grafana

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

### Métricas de Pure Storage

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

### Métricas de NetApp

```promql
# Métricas de NetApp Harvest (https://netapp.github.io/harvest/)
# Uso por volumen (%)
volume_size_used_percent

# IOPS por LUN (Harvest ya los entrega por segundo)
lun_read_ops + lun_write_ops

# Latencia en microsegundos
lun_avg_read_latency
lun_avg_write_latency
```

## 🌐 Monitoreo de Networking

### Métricas de Red Básicas

```promql
# Bandwidth por interface
rate(node_network_receive_bytes_total[5m]) * 8 / 1000000

# Latencia de red (si tienes blackbox exporter)
probe_duration_seconds

# Errores de red
rate(node_network_receive_errs_total[5m])
rate(node_network_transmit_errs_total[5m])

# Conexiones TCP
node_netstat_Tcp_CurrEstab
node_netstat_Tcp_ActiveOpens
```

### Dashboard de Networking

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

## 🔧 Troubleshooting con Jaeger

### Configuración de Jaeger para Producción

Los `values` del chart de Jaeger v1 (con `collector`, `query` y `sampling` por separado) no sirven para el chart actual de la v2, que se configura con `userconfig`, un fichero de configuración al estilo del Collector. Ver [despliegue en Kubernetes](https://www.jaegertracing.io/docs/latest/deployment/kubernetes/).

### Análisis de Traces en Jaeger

```bash
# Buscar traces por servicio
curl -G "http://jaeger:16686/api/traces" \
  --data-urlencode "service=my-service" \
  --data-urlencode "limit=20"

# Buscar traces con errores
curl -G "http://jaeger:16686/api/traces" \
  --data-urlencode "service=my-service" \
  --data-urlencode "tags={\"error\":\"true\"}"

# Buscar traces por duración
curl -G "http://jaeger:16686/api/traces" \
  --data-urlencode "service=my-service" \
  --data-urlencode "maxDuration=5s"
```

### Consultas TraceQL en Grafana

TraceQL es el lenguaje de Grafana Tempo, no de Jaeger: estas consultas solo sirven si guardas las trazas en Tempo.

```traceql
# Traces lentas
{ duration > 5s }

# Traces con errores
{ status = error }

# Traces por servicio y operación
{ resource.service.name = "my-service" && name = "http_request" }

# Traces con tags específicos
{ resource.service.name = "api-gateway" && span.http.status_code = 500 }
```

## 🚀 Configuración de Producción

### Alta Disponibilidad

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

### Backup y Recuperación

```bash
# Copia de Grafana (mejor sin cambios en curso)
kubectl exec -n observability deploy/prometheus-grafana -c grafana -- \
  tar czf - -C /var/lib/grafana . > grafana-backup.tar.gz
```

Copiar con `tar` los datos de Prometheus o Loki en marcha no garantiza una copia consistente: usa instantáneas del volumen (CSI o [Velero](../backups/kubernetes_backup.md)).

## 📊 SLOs y SLIs

### Definición de SLOs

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

### Dashboard de SLOs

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

## 🛠️ Comandos Útiles

```bash
# Ver estado de componentes
kubectl get pods -n observability
kubectl get svc -n observability

# Logs de troubleshooting
kubectl logs -n observability -l app.kubernetes.io/name=prometheus --tail=100
kubectl logs -n observability -l app.kubernetes.io/name=grafana --tail=100

# Reiniciar componentes
kubectl rollout restart deployment/prometheus-grafana -n observability
kubectl rollout restart statefulset/prometheus-prometheus-kube-prometheus-prometheus -n observability

# Ver alertas activas
kubectl port-forward -n observability svc/prometheus-kube-prometheus-alertmanager 9093:9093
# Luego: http://localhost:9093

# Backup de configuraciones
kubectl get configmap -n observability -o yaml > observability-configs.yaml

# Ver métricas de Prometheus
kubectl port-forward -n observability svc/prometheus-kube-prometheus-prometheus 9090:9090
# Luego: http://localhost:9090

# Consultas directas a Loki
kubectl port-forward -n observability svc/loki 3100:3100
curl -G "http://localhost:3100/loki/api/v1/query_range" --data-urlencode 'query={namespace="default"}'

# Ver traces en Jaeger
kubectl port-forward -n observability svc/jaeger 16686:16686
# Luego: http://localhost:16686

# Monitoreo de recursos
kubectl top nodes
kubectl top pods -n observability

# Ver eventos de Kubernetes
kubectl get events -n observability --sort-by=.metadata.creationTimestamp

# Debug de ServiceMonitors
kubectl get servicemonitor -n observability
kubectl describe servicemonitor prometheus-kube-prometheus -n observability
```

## Referencias

### Documentación Oficial
- [Prometheus Documentation](https://prometheus.io/docs/)
- [Grafana Documentation](https://grafana.com/docs/)
- [Loki Documentation](https://grafana.com/docs/loki/)
- [Jaeger Documentation](https://www.jaegertracing.io/docs/)
- [OpenTelemetry Documentation](https://opentelemetry.io/docs/)
- [Alertmanager Documentation](https://prometheus.io/docs/alerting/latest/alertmanager/)

### Dashboards y Configuraciones
- [Grafana Dashboards Gallery](https://grafana.com/grafana/dashboards/)
- [Awesome Prometheus Alerts](https://samber.github.io/awesome-prometheus-alerts/)
- [Prometheus Monitoring Mixins](https://monitoring.mixins.dev/)

### Comunidad y Soporte
- [Prometheus Community](https://prometheus.io/community/)
- [Grafana Community](https://community.grafana.com/)
- [Kubernetes Slack (#monitoring)](https://slack.k8s.io/)

### Libros y Cursos
- [Prometheus: Up & Running](https://www.oreilly.com/library/view/prometheus-up/9781492034131/)
- [Monitoring Kubernetes](https://www.oreilly.com/library/view/monitoring-kubernetes/9781492052685/)
- [Distributed Tracing in Practice](https://www.oreilly.com/library/view/distributed-tracing-in/9781492056638/)
- [Zabbix 8.0 LTS: monitorización de servidores y red](zabbix.md)
- [Observabilidad: Centralización de Logs con Wazuh](wazuh_logs.md)
- [Monitorización con Uptime Kuma](uptime_kuma.md)
- [Nagios Core: monitorización clásica con plugins](nagios.md)

## ✅ Checklist Completo de Implementación

### Instalación Base
- [ ] Namespace `observability` creado
- [ ] Prometheus instalado con Helm
- [ ] Grafana instalado con Helm
- [ ] Loki instalado con Helm
- [ ] Jaeger instalado con Helm
- [ ] OpenTelemetry Collector configurado

### Configuración
- [ ] Servicios expuestos correctamente
- [ ] Data sources configurados en Grafana
- [ ] Reglas de alerting definidas
- [ ] Dashboards básicos importados

### Monitoreo Avanzado
- [ ] Dashboards personalizados para Kubernetes
- [ ] Instrumentación OpenTelemetry en aplicaciones
- [ ] Alerting con enrutamiento por equipos
- [ ] Monitoreo de storage (Ceph/Pure/NetApp)
- [ ] Monitoreo de networking
- [ ] SLOs y SLIs definidos

### Producción
- [ ] Alta disponibilidad configurada
- [ ] Persistencia de datos habilitada
- [ ] Backups automáticos configurados
- [ ] Seguridad (TLS, RBAC) implementada
- [ ] Retención de datos optimizada
- [ ] Monitoreo de costos habilitado

### Troubleshooting
- [ ] Runbooks documentados
- [ ] Alertas con contexto suficiente
- [ ] Tracing distribuido operativo
- [ ] Logs centralizados funcionando
- [ ] Métricas de rendimiento recopiladas
