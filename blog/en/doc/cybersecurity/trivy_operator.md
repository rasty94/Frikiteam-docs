---
title: "Knowing what is vulnerable in your cluster today, not the day you built it"
description: "Trivy Operator rescans what is running and keeps the results inside Kubernetes itself: install it, read them and get alerted."
updated: 2026-12-26
---

The pipeline scanned the image, it came out clean and got deployed. Four months later it is still there, untouched, and meanwhile new flaws have been published in libraries it carries.

[Trivy Operator](https://aquasecurity.github.io/trivy-operator/latest/) looks at what is running. It lives inside the cluster, scans the workloads and stores each report as one more Kubernetes resource, which you query with `kubectl`.

## Installing it without drowning in results

```bash
helm repo add aqua https://aquasecurity.github.io/helm-charts
helm repo update
helm install trivy-operator aqua/trivy-operator \
  -n trivy-system --create-namespace \
  --set trivy.ignoreUnfixed=true \
  --set 'trivy.severity=HIGH\,CRITICAL' \
  --set serviceMonitor.enabled=true
```

The first two options are what make the report readable. `ignoreUnfixed` leaves out whatever has no patch yet, and the severity stays at high and critical. I would start like that and widen the filter once the urgent things are dealt with.

The third is for Prometheus and requires the Prometheus Operator to be installed. If you do not have it, drop it.

## Reading what it finds

A while after installing, reports start showing up:

```bash
kubectl get vulnerabilityreports -A
kubectl get configauditreports -A
kubectl get exposedsecretreports -A
kubectl get rbacassessmentreports -A
```

The first one is about images. The other three look at how your manifests are written, whether there are secrets inside the images and which permissions you are handing out. For the details of one, use `kubectl describe` or `-o yaml` on its name.

Faced with a result, the useful question is whether there is a fixed version. Often rebuilding the image on an updated base is enough. If there is none, write down why you accept it and look at it again later.

Reports do not last forever. By default they [expire after 24 hours](https://github.com/aquasecurity/trivy-operator/blob/main/deploy/helm/values.yaml) and the operator scans again, so what you read reflects what is known today and not what was known when you deployed. That is the reason to install it. It also means that a report disappearing for a while does not mean the flaw has been fixed.

## Getting alerted

Nobody is going to run those commands every morning. The operator exposes metrics, and with a Prometheus rule you can get the alert:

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
    - alert: TrivyHighVulnerabilities
      expr: sum by (namespace, image_repository, image_tag, severity) (trivy_image_vulnerabilities{severity=~"High|Critical"}) > 0
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "Image with high or critical vulnerabilities"
```

Watch the capitals. In the reports the severity is `HIGH`, but in the metric label it is `High`. A rule written with `HIGH` raises no error and never fires, which is the worst way to fail.

Depending on how your Prometheus is configured, the rule and the `ServiceMonitor` may need a particular label to be picked up. Check in the interface that the metric exists before trusting the alert. The installation and the rule are untested on a cluster.

## What it does not do

It blocks nothing. It tells you there is an image with a critical flaw and lets it keep running. Preventing the deployment is the job of admission control, Kyverno for instance, and I would set that up later: first it pays to know how much would get blocked.

And a note on trusting the scanner. In March 2026 an attacker [published malicious Trivy versions](https://github.com/aquasecurity/trivy/security/advisories/GHSA-69fq-xp46-6x23) (0.69.4 to 0.69.6) with stolen credentials. A tool that reads all your images deserves the same care as any other: pinned versions and an eye on the project's advisories.

## Where to go next

The [Trivy Operator page in the documentation](https://docs.frikiteam.es/en/doc/cybersecurity/trivy_operator/) is the short reference. To scan before deploying there is [Vulnerability scanning](escaneo_vulnerabilidades.md), and to sign and verify images, [Supply Chain Security](supply_chain_security.md).
