---
title: "Do you need a service mesh? How to tell, and which one to pick if you do"
description: "What a mesh really solves, when it is overkill and how to choose between Istio, Linkerd and Cilium."
updated: 2026-12-26
---

You have dozens of microservices talking to each other in plaintext. One team wants to send 5% of traffic to a new version, another asks why checkout takes so long and security demands encryption inside the cluster. Someone says: "Let's add a service mesh."

They may be right. But it is the piece of infrastructure I have most often seen installed without anyone knowing exactly which problem it was solving, so it is worth asking first.

## What it does

A mesh puts a proxy in the path between your services and applies there what you would otherwise have to code into each one. It encrypts and identifies both ends with mTLS and renews the certificates. It measures requests, errors and latency between every pair of services without touching the code. It splits traffic by percentage. It retries and times out.

What it does not do is fix a slow application. Nor does it give you complete traces: if your code does not forward the `traceparent` header from the incoming request to the outgoing ones, traces will come out broken.

## When I would not add it

If you have a handful of services and know their calls by heart, the mesh adds more than it removes. The same goes if everything is in one language and a shared library already gives you retries and timeouts.

Often the requirement is smaller than it sounds. If it is "the frontend may only talk to the API", that is a [NetworkPolicy](../cybersecurity/kubernetes_security.md). If it is "TLS and routes for incoming traffic", it is an Ingress or Gateway API. If it is "traffic must be encrypted", without requiring per-service identity, the WireGuard encryption of your pod network (Cilium and Calico have it) costs a good deal less.

And the condition that weighs the most: someone has to own it. With a mesh, a 503 error can come from the application, from either of the two proxies, from a timeout, from a certificate or from a badly written policy. If nobody is going to upgrade it and know how to debug it, do not install it.

## Which one, if the answer is yes

**Linkerd** is where I would start. mTLS between meshed pods is on with no configuration, it uses a small proxy written in Rust and it has few concepts. Before choosing it, look at its [release policy](https://linkerd.io/releases/): the open source project publishes *edge* releases, and stable ones come through third-party distributions such as Buoyant's.

**Istio in ambient mode** is the option if you need fine-grained routing and authorization rules. It does not put a container in every pod: a per-node agent, `ztunnel`, takes care of encryption, and only where you ask for HTTP features do you deploy an extra proxy, the *waypoint*.

**Cilium** makes sense if it is already the cluster's network plugin. It encrypts with WireGuard or IPsec, observes with Hubble and splits traffic between services through [GAMMA](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gamma/). It falls short on retries and on ejecting failing instances. And do not count on its mutual authentication: it is [deprecated and will disappear in 1.21](https://docs.cilium.io/en/stable/network/servicemesh/mutual-authentication/mutual-authentication/).

On performance I am not going to give you figures: they depend on your traffic and your nodes. What does change is where you pay. With one proxy per pod, a thousand pods are a thousand proxies; with per-node agents, the cost grows with the nodes.

## Trying it without committing

With Istio ambient you can join namespace by namespace:

```bash
istioctl install --set profile=ambient --skip-confirmation
kubectl label namespace mi-app istio.io/dataplane-mode=ambient
istioctl ztunnel-config workloads
```

The last command confirms which workloads are in. By default, unencrypted traffic from anything outside the mesh is still accepted. Once the metrics say everything arrives encrypted, you can require it:

```yaml
apiVersion: security.istio.io/v1
kind: PeerAuthentication
metadata:
  name: default
  namespace: mi-app
spec:
  mtls:
    mode: STRICT
```

If you apply this from the start, you instantly cut off clients that are not in the mesh.

Untested on a cluster: the steps come from the documentation.

## Where to go next

The [full comparison in the documentation](https://docs.frikiteam.es/en/doc/kubernetes/service_mesh/) has the installation of all three, authorization policies and traffic splitting. Before installing anything, read the [Istio ambient guide](https://istio.io/latest/docs/ambient/getting-started/).
