---
title: "Trivy Operator: Continuous Scanning in Kubernetes"
description: "Continuous Kubernetes security scanning with Trivy Operator: automated vulnerability, RBAC and misconfiguration reports."
updated: 2026-12-26
tags: ['cybersecurity', 'kubernetes', 'vulnerability-scanning', 'devsecops', 'monitoring']
difficulty: intermediate
estimated_time: 5 min
category: Cybersecurity
status: published
last_reviewed: 2026-12-26
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Trivy Operator: Continuous Scanning in Kubernetes

Keep an eye on images, configurations and cluster resources with continuous findings, policies and alerts.

## Quick Install

```bash
helm repo add aqua https://aquasecurity.github.io/helm-charts
helm repo update
helm install trivy-operator aqua/trivy-operator -n trivy-system --create-namespace \
  --set trivy.ignoreUnfixed=true \
  --set 'trivy.severity=HIGH\,CRITICAL'
```

## Resources It Creates
- VulnerabilityReports (per image)
- ConfigAuditReports (per Kubernetes object)
- ExposedSecretReports (secret discovery)
- RbacAssessmentReports (RBAC findings)

Querying the reports:
```bash
kubectl get vulnerabilityreports -A
kubectl get configauditreports -A
kubectl get rbacassessmentreports -A
```

## Alerting with PrometheusRule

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
    - alert: TrivyHighVulns
      expr: sum by (namespace, image_repository, image_tag, severity) (trivy_image_vulnerabilities{severity=~"High|Critical"}) > 0
      for: 5m
      labels:
        severity: warning
      annotations:
        summary: "High severity vulnerabilities detected"
        description: "Trivy Operator reports HIGH/CRITICAL findings in images"
```

## Blocking at admission

Trivy Operator reports, it does not block. Rejecting deployments needs an admission controller; with Kyverno, use the CEL-based policies, because `ClusterPolicy` is no longer executed as of Kyverno 1.20. There is an image verification example in [Supply Chain Security](supply_chain_security.md).

## Best Practices
- Run Trivy Operator in a dedicated namespace with restrictive Pod Security Admission
- Set `trivy.ignoreUnfixed=true` to cut down the initial noise
- Export metrics to Prometheus and alert via Slack/Email
- Review RBAC and exposed-secret findings on a regular basis

## References

- [Trivy Operator: documentation](https://aquasecurity.github.io/trivy-operator/latest/)
- [Kyverno: documentation](https://kyverno.io/docs/)
- [Prometheus Operator: documentation](https://prometheus-operator.dev/docs/)
- [Vulnerability Scanning](escaneo_vulnerabilidades.md)
- [Kubernetes Security](kubernetes_security.md)
- [Supply Chain Security: SBOM, SLSA and Image Signing](supply_chain_security.md)
