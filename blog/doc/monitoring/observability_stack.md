---
title: "Prometheus en Kubernetes: que las métricas sigan ahí tras un reinicio"
description: "Instalar kube-prometheus-stack con disco persistente, comprobar qué está leyendo, hacer que las alertas lleguen a Telegram y saber cuándo añadir logs y trazas."
updated: 2026-12-26
---

Instalas el chart de monitorización en tu clúster, abres Grafana y hay paneles llenos de gráficas. Perfecto. Semanas después un nodo se reinicia, el pod de Prometheus vuelve a nacer y todo el histórico ha desaparecido.

No es un fallo. [kube-prometheus-stack](https://github.com/prometheus-community/helm-charts/tree/main/charts/kube-prometheus-stack) no pide disco si no se lo dices, y Grafana tampoco guarda nada de lo que crees desde la interfaz. Primero hay que dejar bien las métricas y las alertas. Los logs y las trazas pueden esperar.

## Instalar con disco

Necesitas un clúster con una `StorageClass` por defecto. Guarda esto como `monitoring.yaml`:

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

`retentionSize` queda por debajo del disco a propósito, para que Prometheus borre lo viejo antes de llenarlo. `Recreate` evita que una actualización de Grafana se quede esperando un volumen que aún tiene el pod anterior. Y la línea del selector hace que Prometheus recoja cualquier `ServiceMonitor` del clúster, no solo los de esta instalación.

```bash
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm repo update
helm install prometheus prometheus-community/kube-prometheus-stack \
  --namespace observability --create-namespace \
  -f monitoring.yaml --wait
kubectl get pvc -n observability
```

Los volúmenes deben salir en `Bound`. Si siguen en `Pending`, falta la `StorageClass`.

## Mirar qué está leyendo

La contraseña de Grafana está en un secreto:

```bash
kubectl get secret -n observability prometheus-grafana \
  -o jsonpath="{.data.admin-password}" | base64 --decode; echo
kubectl port-forward -n observability svc/prometheus-grafana 3000:80
```

Entra en `localhost:3000` como `admin`. Antes de fiarte de los paneles, reenvía también el puerto 9090 del servicio `prometheus-kube-prometheus-prometheus` y abre *Status → Targets*. Lo que salga caído ahí es un hueco en tus gráficas. En distribuciones como k3s es normal que algunos componentes del plano de control no respondan como en un clúster estándar.

## Que las alertas lleguen

El chart trae muchas reglas ya escritas, pero por defecto Alertmanager las manda a un receptor llamado `null`. Es decir, a ningún sitio. Para Telegram, guarda el token del bot en un secreto, desde un fichero para que no quede en el historial:

```bash
kubectl create secret generic telegram -n observability --from-file=token=./telegram.token
```

Añade esto a `monitoring.yaml`, con el identificador de tu chat:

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

Aplica el cambio con `helm upgrade prometheus prometheus-community/kube-prometheus-stack -n observability -f monitoring.yaml`.

`Watchdog` es una alerta que está siempre encendida para demostrar que la cadena funciona, por eso se descarta. Lo mismo te recuerda que si el clúster entero cae, Alertmanager cae con él. Un [monitor externo](uptime_kuma.md) cubre ese caso.

Recién instalado puede que te lleguen varios avisos a la vez. Míralos uno a uno antes de silenciar nada.

## Logs y trazas, cuando las métricas ya sirvan

Las métricas te dicen que algo va mal. Si después pasas el rato haciendo `kubectl logs` pod por pod, toca añadir Loki. Ojo con las guías antiguas: el chart `loki-stack` está obsoleto y [Promtail llegó a su fin de vida en marzo de 2026](https://grafana.com/docs/loki/latest/send-data/promtail/). Hoy se usa el [chart de Loki que mantiene la comunidad](https://grafana.com/docs/loki/latest/setup/install/helm/) y [Grafana Alloy](https://grafana.com/docs/alloy/latest/collect/logs-in-kubernetes/) para recoger.

Las trazas las dejaría para cuando tengas varios servicios que se llaman entre sí y no sepas cuál es el lento. Exigen instrumentar el código con OpenTelemetry. Si eliges Jaeger, que sea la v2, porque [la v1 ya no recibe actualizaciones](https://www.jaegertracing.io/download/).

Sin probar en un clúster: el chart y sus valores están contrastados con la documentación.

## Para seguir

La [página completa del stack de observabilidad](https://docs.frikiteam.es/doc/monitoring/observability_stack/) tiene la instalación de Loki, Jaeger y el Collector, además de reglas y consultas. Antes de dar por buena tu monitorización, piensa en cómo [respaldar el clúster](../backups/kubernetes_backup.md).
