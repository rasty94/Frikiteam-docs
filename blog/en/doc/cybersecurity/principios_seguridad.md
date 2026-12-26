---
title: "If someone gets into a container, stop them there: three locks in Kubernetes"
description: "Least privilege and defence in depth applied to a Deployment: what the container can do, what it can ask the API for and who it can talk to."
updated: 2026-12-26
---

One of your applications has a flaw and someone manages to run commands inside its container. From then on, what matters is how much they can do from there. In many clusters the answer is quite a lot, because nobody changed the defaults.

The usual principles (layers, least privilege, trusting nobody just because they are inside the network) turn into three questions about that container.

## What can it do on its own machine

A container that runs as root and can escalate privileges makes the next step much easier. You fix it in the Deployment itself:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      automountServiceAccountToken: false
      securityContext:
        runAsNonRoot: true
        seccompProfile:
          type: RuntimeDefault
      containers:
        - name: web
          image: nginxinc/nginx-unprivileged:stable-alpine
          ports:
            - containerPort: 8080
          securityContext:
            allowPrivilegeEscalation: false
            capabilities:
              drop: ["ALL"]
```

The image matters. With `runAsNonRoot`, an image built to start as root will not come up, which is why the example uses the unprivileged Nginx variant, listening on 8080.

## What can it ask the API for

The `automountServiceAccountToken: false` line in the example answers this one. By default, every pod [gets a token mounted](https://kubernetes.io/docs/tasks/configure-pod-container/configure-service-account/) to talk to the Kubernetes API. A web server does not need it, so do not give it one.

If an application does use the API, give it its own ServiceAccount with a `Role` limited to its namespace and to the verbs it uses. `cluster-admin` "so it works now" is the fastest way to turn a flaw in a website into the loss of the whole cluster.

## Who can it talk to

Without network policies, a pod can open connections to any other pod in the cluster, including another team's database. The way out is to deny everything in the namespace and open what is needed:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: denegar-todo
spec:
  podSelector: {}
  policyTypes: ["Ingress", "Egress"]
---
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: permitir-dns
spec:
  podSelector: {}
  policyTypes: ["Egress"]
  egress:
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

The second policy is not optional: if you cut egress without allowing DNS, applications stop resolving names and it looks like everything is down. After that you will need one rule per legitimate connection, starting with who may reach port 8080 on `web`.

There is a worse trap. NetworkPolicies are only enforced if the cluster's network plugin implements them. If it does not, the API accepts them all the same and they filter nothing. Check it by trying a connection that should fail.

## Where to start without breaking things

Do not apply all three to everything at once. Pick a service exposed to the internet, in a test namespace, and go in this order: token, `securityContext`, network. Each step breaks different things, so you know which one it was.

None of these locks replaces updating the vulnerable application. What they do is keep the failure where it happened. The manifests have not been tried on a cluster: they are checked against the Kubernetes documentation.

## Where to go next

The [security principles page](https://docs.frikiteam.es/en/doc/cybersecurity/principios_seguridad/) covers the layers and the full checklist. To go beyond a flat network, [Zero Trust in practice](zero_trust.md).
