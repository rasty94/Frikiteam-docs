---
title: "Zero Trust en Práctica"
description: "Cómo aplicar Zero Trust en infraestructura real: identidad fuerte, mTLS, microsegmentación y verificación continua por petición."
updated: 2026-12-26
tags: ['cybersecurity', 'zero-trust', 'encryption', 'identity', 'devsecops', 'kubernetes']
difficulty: intermediate
estimated_time: 6 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-26
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Zero Trust en Práctica

Implementa identidades fuertes, mTLS, control de acceso mínimo y validación continua de postura.

## Principios Clave
- Identidad primero (workload identity con SPIFFE/SPIRE)
- mTLS extremo a extremo (servicio ↔ servicio)
- Menor privilegio (RBAC/ABAC, políticas de admisión)
- Segmentación (NetworkPolicies, control de egress)
- Verificación continua (escaneo y postura)

## Identidades de Servicio (SPIFFE/SPIRE)

```bash
# Instalar SPIRE Server/Agent (Helm chart oficial)
helm repo add spiffe https://spiffe.github.io/helm-charts-hardened/
helm upgrade --install spire-crds spiffe/spire-crds -n spire-server --create-namespace
helm upgrade --install spire spiffe/spire -n spire-server

# Ejemplo de SPIFFE ID emitido a un deployment
kubectl apply -f - <<'EOF'
apiVersion: spire.spiffe.io/v1alpha1
kind: ClusterSPIFFEID
metadata:
  name: api-frontend
spec:
  className: spire-server-spire   # <namespace>-<release> del chart; sin esto se ignora
  spiffeIDTemplate: "spiffe://example.org/ns/{{ .PodMeta.Namespace }}/sa/{{ .PodSpec.ServiceAccountName }}"
  podSelector:
    matchLabels:
      app: api-frontend
EOF
```

## mTLS con Service Mesh (Istio)

```yaml
# Política mTLS estricta en namespace "prod"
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
# AuthorizationPolicy de menor privilegio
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

`principals` se escribe sin el prefijo `spiffe://` y con el [trust domain de la malla](https://istio.io/latest/docs/reference/config/security/authorization-policy/) (`cluster.local` por defecto). Istio emite sus propias identidades; para usar las de SPIRE hay que [integrarlos](https://istio.io/latest/docs/ops/integrations/spire/) y entonces el trust domain es el de SPIRE.

## Segmentación de Red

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
      port: 15012   # istiod: sin esto el sidecar no recibe certificados
  - to:             # DNS: sin esto el pod no resuelve nombres
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

## Políticas de Admisión (OPA Gatekeeper)

```yaml
# Requiere la ConstraintTemplate K8sRequiredLabels (librería de Gatekeeper)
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

## Postura Continua
- Escaneo de imágenes y manifiestos (Trivy, Checkov)
- Revisiones periódicas de RBAC (rbac-police)
- Detección de drift y baseline (Kyverno policies en modo audit/enforce)

## Checklist Rápido
- mTLS obligatorio entre servicios
- Identidades workload (SPIFFE/SPIRE) emitidas y verificadas
- NetworkPolicies por defecto deny-all + reglas mínimas
- Políticas de admisión para etiquetas, límites y firma de imágenes
- Escaneo continuo de imágenes/manifiestos y revisión de RBAC

## Referencias

- [NIST SP 800-207: Zero Trust Architecture](https://csrc.nist.gov/pubs/sp/800/207/final)
- [SPIFFE/SPIRE: documentación](https://spiffe.io/docs/latest/)
- [spire-controller-manager](https://github.com/spiffe/spire-controller-manager)
- [Istio: PeerAuthentication](https://istio.io/latest/docs/reference/config/security/peer_authentication/)
- [OPA Gatekeeper](https://open-policy-agent.github.io/gatekeeper/website/docs/)
- [Principios de Seguridad](principios_seguridad.md)
