---
title: "Three locks for a freshly installed Kubernetes cluster"
description: "Pod Security Admission, NetworkPolicies and least privilege: where to start locking down a cluster and what breaks when you do."
updated: 2026-12-26
---

You have just built a cluster, you deploy your first application and everything works on the first try. It works, among other reasons, because almost nothing stands in its way: any pod can talk to any other and, if the image starts as `root`, nobody complains.

Locking down a whole cluster could fill a book. If you have to choose where to start, I would begin with three things that ship with Kubernetes: what a pod can do, who it can talk to and what it can ask the API for.

## What a pod can do

Kubernetes defines three levels, the [Pod Security Standards](https://kubernetes.io/docs/concepts/security/pod-security-standards/): `privileged`, `baseline` and `restricted`. You apply them with namespace labels, with nothing to install.

Do not start by enforcing. First ask what would break:

```bash
kubectl label --dry-run=server --overwrite ns --all \
  pod-security.kubernetes.io/enforce=baseline
```

`--dry-run=server` changes nothing, but it returns a warning for every namespace with pods that do not comply. Once that is clean, enforce `baseline` and leave `restricted` in warning mode while you fix the rest:

```bash
kubectl label --overwrite ns produccion \
  pod-security.kubernetes.io/enforce=baseline \
  pod-security.kubernetes.io/warn=restricted
```

`enforce` rejects new pods and leaves running ones alone, so the surprise may arrive days later, on the next deployment.

To pass `restricted`, a container needs at least this:

```yaml
securityContext:
  runAsNonRoot: true
  allowPrivilegeEscalation: false
  capabilities:
    drop: ["ALL"]
  seccompProfile:
    type: RuntimeDefault
```

The image has to be able to run without `root`. Many official images cannot as they come, and that is where most of the work is.

## Who it can talk to

By default, everyone. The usual approach is to cut everything in the namespace and open what you need. Before applying it, make sure your network plugin [enforces NetworkPolicies](https://kubernetes.io/docs/concepts/services-networking/network-policies/): if it does not, the object is created anyway and filters nothing.

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: cerrar-todo
  namespace: produccion
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: permitir-dns
  namespace: produccion
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
    - to:
        - namespaceSelector: {}
      ports:
        - { protocol: UDP, port: 53 }
        - { protocol: TCP, port: 53 }
```

The second one is the one people forget. Without it nothing resolves names, and the errors you see talk about connections, not DNS. Note also that you have cut both directions: for the frontend to reach the backend you need an egress rule on the first and an ingress rule on the second.

## What it can ask the API for

Every pod gets a *ServiceAccount* token by default. If your application does not talk to the Kubernetes API, which is the usual case, take it away:

```yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: mi-app
  namespace: produccion
automountServiceAccountToken: false
```

Use that account in the Deployment's `serviceAccountName`. If it does need the API, give it a `Role` limited to its namespace and to the specific resources. Watch out with Secrets: the `list` verb [already lets you read their contents](https://kubernetes.io/docs/concepts/security/rbac-good-practices/), not just see their names.

To find out what an account can do right now, ask the cluster:

```bash
kubectl auth can-i --list -n produccion \
  --as=system:serviceaccount:produccion:mi-app
```

## What is left out

This does not give you a secure cluster; it gives you one that is no longer wide open. Secret encryption, image scanning, API auditing and custom policies with Kyverno or Gatekeeper are still missing. I would not add a policy engine until Pod Security falls short.

These examples are checked against the documentation and untested on a cluster. Try them on a test one.

## Where to go next

The [full Kubernetes security page](https://docs.frikiteam.es/en/doc/cybersecurity/kubernetes_security/) covers RBAC, secrets, scanning and auditing. To scan what you already have deployed there is [Trivy Operator](trivy_operator.md).
