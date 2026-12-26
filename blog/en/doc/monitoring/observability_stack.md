---
title: "Prometheus on Kubernetes: keeping your metrics after a restart"
description: "Install kube-prometheus-stack with persistent disks, check what it is scraping, get the alerts to Telegram and know when to add logs and traces."
updated: 2026-12-26
---

You install the monitoring chart in your cluster, open Grafana and there are dashboards full of graphs. Great. Weeks later a node reboots, the Prometheus pod is born again and all the history is gone.

It is not a bug. [kube-prometheus-stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack) does not ask for a disk unless you tell it to, and Grafana does not keep what you create in the UI either. Get metrics and alerts right first. Logs and traces can wait.

## Install with disks

You need a cluster with a default `StorageClass`. Save this as `monitoring.yaml`:

```yaml
prometheus:
  prometheusSpec:
    retention: 30d
    retentionSize: 50GB
    serviceMonitorSelectorNilUsesHelmValues: false
    storageSpec:
      volumeClaimTemplate:
        spec:
          accessModes: ["ReadWriteOnce"]
          resources:
            requests:
              storage: 60Gi
grafana:
  persistence:
    enabled: true
  deploymentStrategy:
    type: Recreate
```

`retentionSize` is below the disk size on purpose, so that Prometheus deletes old data before filling it. `Recreate` stops a Grafana upgrade from waiting for a volume the previous pod still holds. And the selector line makes Prometheus pick up any `ServiceMonitor` in the cluster, not only those from this install.

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace observability --create-namespace \
  -f monitoring.yaml --wait
kubectl get pvc -n observability
```

The volumes should show `Bound`. If they stay `Pending`, the `StorageClass` is missing.

## Look at what it is scraping

The Grafana password is in a secret:

```bash
kubectl get secret -n observability prometheus-grafana \
  -o jsonpath="{.data.admin-password}" | base64 --decode; echo
kubectl port-forward -n observability svc/prometheus-grafana 3000:80
```

Open `localhost:3000` as `admin`. Before trusting the dashboards, also forward port 9090 of the `prometheus-kube-prometheus-prometheus` service and open *Status → Targets*. Whatever shows as down there is a gap in your graphs. On distributions such as k3s it is normal for some control plane components not to answer as they would in a standard cluster.

## Making the alerts arrive

The chart brings many rules already written, but by default Alertmanager sends them to a receiver called `null`. That is, nowhere. For Telegram, keep the bot token in a secret, loaded from a file so that it stays out of your shell history:

```bash
kubectl create secret generic telegram -n observability --from-file=token=./telegram.token
```

Add this to `monitoring.yaml`, with your chat ID:

```yaml
alertmanager:
  alertmanagerSpec:
    secrets: ["telegram"]
  config:
    route:
      group_by: ["namespace"]
      receiver: telegram
      routes:
        - receiver: "null"
          matchers:
            - alertname = "Watchdog"
    receivers:
      - name: "null"
      - name: telegram
        telegram_configs:
          - bot_token_file: /etc/alertmanager/secrets/telegram/token
            chat_id: 123456789
```

Apply the change with `helm upgrade prometheus prometheus-community/kube-prometheus-stack -n observability -f monitoring.yaml`.

`Watchdog` is an alert that is always firing to prove that the chain works, which is why it is discarded. It also reminds you that if the whole cluster goes down, Alertmanager goes with it. An [external monitor](uptime_kuma.md) covers that case.

Right after installing you may get several alerts at once. Look at them one by one before silencing anything.

## Logs and traces, once metrics are useful

Metrics tell you something is wrong. If you then spend your time running `kubectl logs` pod by pod, it is time to add Loki. Beware of old guides: the `loki-stack` chart is deprecated and [Promtail reached end of life in March 2026](https://grafana.com/docs/loki/latest/send-data/promtail/). Today you use the [community-maintained Loki chart](https://grafana.com/docs/loki/latest/setup/install/helm/) and [Grafana Alloy](https://grafana.com/docs/alloy/latest/collect/logs-in-kubernetes/) to collect.

I would leave traces for when you have several services calling each other and do not know which one is slow. They require instrumenting the code with OpenTelemetry. If you choose Jaeger, make it v2, because [v1 no longer gets updates](https://www.jaegertracing.io/download/).

Not tested on a cluster: the chart and its values are checked against the documentation.

## Where to go next

The [full observability stack page](https://docs.frikiteam.es/en/doc/monitoring/observability_stack/) has the installation of Loki, Jaeger and the Collector, plus rules and queries. Before calling your monitoring done, think about how to [back up the cluster](../backups/kubernetes_backup.md).
