---
title: "Zero Trust in Practice"
description: "Applying Zero Trust to real infrastructure: strong identity, mTLS, micro-segmentation and per-request verification."
updated: 2026-12-26
tags: ['cybersecurity', 'zero-trust', 'encryption', 'identity', 'devsecops', 'kubernetes']
difficulty: intermediate
estimated_time: 6 min
category: Cybersecurity
status: published
last_reviewed: 2026-12-26
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Zero Trust in Practice

Roll out strong identities, mTLS, least-privilege access control and continuous posture validation.

## Core Principles
- Identity first (workload identity with SPIFFE/SPIRE)
- End-to-end mTLS (service ↔ service)
- Least privilege (RBAC/ABAC, admission policies)
- Segmentation (NetworkPolicies, egress control)
- Continuous verification (scanning and posture)

## Service Identities (SPIFFE/SPIRE)

```bash
# Install SPIRE Server/Agent (official Helm chart)
helm repo add spiffe https://spiffe.github.io/helm-charts-hardened/
helm upgrade --install spire-crds spiffe/spire-crds -n spire-server --create-namespace
helm upgrade --install spire spiffe/spire -n spire-server

# Example of a SPIFFE ID issued to a deployment
kubectl apply -f - <<'EOF'
apiVersion: spire.spiffe.io/v1alpha1
kind: ClusterSPIFFEID
metadata:
  name: api-frontend
spec:
  className: spire-server-spire   # <namespace>-<release> of the chart; without it this is ignored
  spiffeIDTemplate: "spiffe://example.org/ns/{{ .PodMeta.Namespace }}/sa/{{ .PodSpec.ServiceAccountName }}"
  podSelector:
    matchLabels:
      app: api-frontend
EOF
```

## mTLS with a Service Mesh (Istio)

```yaml
# Strict mTLS policy in the "prod" namespace
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: prod
spec:
  mtls:
    mode: STRICT
```

```yaml
# Least-privilege AuthorizationPolicy
apiVersion: security.istio.io/v1
kind: AuthorizationPolicy
metadata:
  name: allow-frontend-to-api
  namespace: prod
spec:
  selector:
    matchLabels:
      app: api
  rules:
  - from:
    - source:
        principals: ["cluster.local/ns/prod/sa/frontend"]
    to:
    - operation:
        ports: ["8080"]
```

`principals` is written without the `spiffe://` prefix and with the [mesh trust domain](https://istio.io/latest/docs/reference/config/security/authorization-policy/) (`cluster.local` by default). Istio issues its own identities; to use SPIRE's you have to [integrate them](https://istio.io/latest/docs/ops/integrations/spire/), and then the trust domain is SPIRE's.

## Network Segmentation

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: allow-frontend-to-api
  namespace: prod
spec:
  podSelector:
    matchLabels:
      app: api
  policyTypes: [Ingress, Egress]
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: frontend
    ports:
    - protocol: TCP
      port: 8080
  egress:
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 443
    - protocol: TCP
      port: 15012   # istiod: without this the sidecar gets no certificates
  - to:             # DNS: without this the pod cannot resolve names
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

## Admission Policies (OPA Gatekeeper)

```yaml
# Requires the K8sRequiredLabels ConstraintTemplate (Gatekeeper library)
apiVersion: constraints.gatekeeper.sh/v1beta1
kind: K8sRequiredLabels
metadata:
  name: require-owner-tier
spec:
  match:
    kinds:
      - apiGroups: [""]
        kinds: ["Pod"]
  parameters:
    labels:
      - key: owner
      - key: tier
```

## Continuous Posture
- Scan images and manifests (Trivy, Checkov)
- Review RBAC periodically (rbac-police)
- Detect drift against a baseline (Kyverno policies in audit/enforce mode)

## Quick Checklist
- mTLS mandatory between services
- Workload identities (SPIFFE/SPIRE) issued and verified
- NetworkPolicies default to deny-all plus minimal rules
- Admission policies for labels, limits and image signatures
- Continuous image/manifest scanning and RBAC review

## References

- [NIST SP 800-207: Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)
- [SPIFFE/SPIRE: documentation](https://spiffe.io/docs/latest/)
- [spire-controller-manager](https://github.com/spiffe/spire-controller-manager)
- [Istio: PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/)
- [OPA Gatekeeper](https://open-policy-agent.github.io/gatekeeper/website/docs/)
- [Security Principles](principios_seguridad.md)
