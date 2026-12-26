---
title: "Saber qué está vulnerable en tu cluster hoy, no el día que lo construiste"
description: "Trivy Operator vuelve a escanear lo que está en marcha y deja los resultados en el propio Kubernetes: instalarlo, leerlos y avisar."
updated: 2026-12-26
---

El pipeline escaneó la imagen, salió limpia y se desplegó. Cuatro meses después sigue ahí, sin que nadie la haya tocado, y mientras tanto se han publicado fallos nuevos en librerías que lleva dentro.

[Trivy Operator](https://aquasecurity.github.io/trivy-operator/latest/) mira lo que está corriendo. Vive dentro del cluster, escanea las cargas y guarda cada informe como un recurso más de Kubernetes, que se consulta con `kubectl`.

## Instalarlo sin ahogarte en resultados

```bash
helm repo add aqua https://aquasecurity.github.io/helm-charts
helm repo update
helm install trivy-operator aqua/trivy-operator \
  -n trivy-system --create-namespace \
  --set trivy.ignoreUnfixed=true \
  --set 'trivy.severity=HIGH\,CRITICAL' \
  --set serviceMonitor.enabled=true
```

Las dos primeras opciones son las que hacen que el informe se pueda leer. `ignoreUnfixed` deja fuera lo que todavía no tiene parche, y la severidad se queda en lo alto y crítico. Empezaría así y abriría el filtro cuando lo urgente esté resuelto.

La tercera es para Prometheus y necesita que tengas instalado el Prometheus Operator. Si no lo tienes, quítala.

## Leer lo que encuentra

Al rato de instalarlo empiezan a aparecer informes:

```bash
kubectl get vulnerabilityreports -A
kubectl get configauditreports -A
kubectl get exposedsecretreports -A
kubectl get rbacassessmentreports -A
```

El primero es el de las imágenes. Los otros tres miran cómo están escritos tus manifiestos, si hay secretos metidos en las imágenes y qué permisos estás repartiendo. Para ver el detalle de uno, `kubectl describe` o `-o yaml` sobre su nombre.

Ante un resultado, la pregunta útil es si hay una versión corregida. Muchas veces basta con reconstruir la imagen sobre una base actualizada. Si no la hay, anota por qué lo aceptas y vuelve a mirarlo.

Los informes no son para siempre. Por defecto [caducan a las 24 horas](https://github.com/aquasecurity/trivy-operator/blob/main/deploy/helm/values.yaml) y el operador vuelve a escanear, así que lo que lees refleja lo que se sabe hoy y no lo que se sabía cuando desplegaste. Ese es el motivo de instalarlo. También significa que un informe que desaparece un rato no quiere decir que el fallo se haya arreglado.

## Que te avise

Nadie va a lanzar esos comandos cada mañana. El operador expone métricas, y con una regla de Prometheus puedes recibir el aviso:

```yaml
apiVersion: monitoring.coreos.com/v1
kind: PrometheusRule
metadata:
  name: trivy-operator-alerts
  namespace: trivy-system
spec:
  groups:
  - name: trivy
    rules:
    - alert: TrivyVulnerabilidadesAltas
      expr: sum by (namespace, image_repository, image_tag, severity) (trivy_image_vulnerabilities{severity=~"High|Critical"}) > 0
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "Imagen con vulnerabilidades altas o críticas"
```

Ojo con las mayúsculas. En los informes la severidad es `HIGH`, pero en la etiqueta de la métrica es `High`. Una regla escrita con `HIGH` no da error y no dispara nunca, que es la peor forma de fallar.

Según cómo esté configurado tu Prometheus, la regla y el `ServiceMonitor` pueden necesitar alguna etiqueta concreta para que los recoja. Comprueba en la interfaz que la métrica existe antes de dar la alerta por buena. La instalación y la regla están sin probar en un clúster.

## Lo que no hace

No bloquea nada. Te cuenta que hay una imagen con un fallo crítico y la deja seguir corriendo. Impedir que se despliegue es trabajo de un control de admisión, por ejemplo Kyverno, y lo montaría después: primero conviene saber cuántas cosas quedarían bloqueadas.

Y un apunte sobre confiar en el escáner. En marzo de 2026 un atacante [publicó versiones maliciosas de Trivy](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) (la 0.69.4 a la 0.69.6) con credenciales robadas. Una herramienta que lee todas tus imágenes merece el mismo cuidado que cualquier otra: versiones fijadas y avisos del proyecto a la vista.

## Para seguir

La [página de Trivy Operator en la documentación](https://docs.frikiteam.es/doc/cybersecurity/trivy_operator/) es la referencia corta. Para escanear antes de desplegar está [Escaneo de vulnerabilidades](escaneo_vulnerabilidades.md), y para firmar y verificar imágenes, [Supply Chain Security](supply_chain_security.md).
