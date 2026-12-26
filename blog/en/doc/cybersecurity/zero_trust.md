---
title: "Zero Trust on Kubernetes: let only the frontend talk to the API"
description: "A small case to start with: identity through mTLS, one authorization rule per service and a NetworkPolicy that does not cut off your DNS."
updated: 2026-12-26
---

On a freshly built cluster, any pod can call any other. If someone compromises a secondary container, from there they reach your API just as the frontend does, and the API has no way of telling the difference.

Zero Trust, without the ceremony, means no longer trusting a request just because it comes from inside. [NIST describes it like this](https://csrc.nist.gov/pubs/sp/800/207/final): access is decided by identity and on every request, not by the network you are on. Applying all of it is a long project. Here we close a single path: in the `prod` namespace, only the frontend talks to the API.

## Knowing who is calling

A pod IP changes with every deployment, so it is no use as an identity. A mesh such as Istio gives each workload a certificate tied to its service account and encrypts traffic between them with mTLS. For that, both pods have to be inside the mesh, with their sidecar or in ambient mode.

By default Istio also accepts unencrypted traffic. You change that like this:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: prod
spec:
  mtls:
    mode: STRICT
```

Before applying it, check that everything calling services in `prod` is in the mesh. Whatever is not will stop being able to connect as soon as `STRICT` kicks in.

## Deciding who gets through

With identity in place you can write the rule. You need the frontend to use its own service account, here `frontend`, and not the `default` one it shares with everything else.

```yaml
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

Look at the format of the [principal](https://istio.io/latest/docs/reference/config/security/authorization-policy/): no `spiffe://` in front, and with the mesh trust domain, which defaults to `cluster.local`. If you get it wrong there is no error, it simply does not match and the frontend is left out. And once an allow rule exists, anything that does not fit it is denied.

## Closing the network too

The authorization above is enforced by the sidecar. A `NetworkPolicy` is enforced by the network plugin, underneath, and stays in place if a pod bypasses the mesh. You need a plugin that [implements them](https://kubernetes.io/docs/concepts/services-networking/network-policies/); otherwise the object is created and does nothing.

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
      port: 15012   # istiod: the sidecar requests its certificates here
  - to:
    - namespaceSelector:
        matchLabels:
          kubernetes.io/metadata.name: kube-system
    ports:
    - protocol: UDP
      port: 53
    - protocol: TCP
      port: 53
```

The egress block is where things break. As soon as you restrict `Egress`, everything you do not name is cut off, DNS included. And with Istio, so is port 15012, which the sidecar uses to talk to the control plane. If your API calls a database, add its port before applying anything.

## Checking that it closes

Apply this in a test environment first. Then make two calls: one from the frontend, which has to work, and another from any pod in the same namespace, which has to fail. The second one is what matters. A policy nobody has seen deny anything is an assumption.

## What I would leave for later

SPIRE issues identities to workloads that do not live only in Kubernetes, and Gatekeeper or Kyverno reject deployments that break your rules. Both make sense, just not on day one. With a couple of services, the identity the mesh already brings is enough. Add SPIRE when you have to identify something the mesh does not cover.

And if you do not use a mesh yet, start with the `NetworkPolicy`. It is coarser, because it filters by labels and ports without knowing who anyone is, but it requires nothing more than a network plugin that honours it.

## To go further

SPIFFE/SPIRE identities and admission policies are in the [full documentation page](https://docs.frikiteam.es/en/doc/cybersecurity/zero_trust/). Where these principles come from, in [Security Principles](principios_seguridad.md).

These manifests are untested on a cluster: try them on a test one before taking them to production.
