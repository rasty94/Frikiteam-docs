---
title: "Find out which policy is dropping your Kubernetes traffic with Cilium"
description: "One pod can't reach another and no log explains why. How to use Hubble to see the drops and write network policies from what you observe."
updated: 2026-12-26
---

One pod stops reaching another. It could be DNS, a `NetworkPolicy`, the `Service` or the node's `iptables` table, and none of the four will tell you. A policy that blocks traffic with the standard tooling leaves no trace you can query.

[Cilium](https://docs.cilium.io/en/stable/) changes that. It's a CNI that decides on traffic inside the kernel with eBPF (small programs the kernel verifies before running) and, since everything goes through there, it can tell you what it let through and what it threw away. For me that's the reason to install it, ahead of performance.

## Before you install

Check `uname -r` on every node. The [current requirements](https://docs.cilium.io/en/stable/operations/system_requirements/) ask for kernel 5.10 or later (or an equivalent, such as 4.18 on RHEL 8.10), and some features need more. The old kernels in certain cloud images or on a NAS don't make the cut.

The other condition is that Cilium doesn't coexist with the CNI you already have. Flannel or Calico have to go first; on k3s, the server is started with `--flannel-backend=none --disable-network-policy`.

With that done, the short path is the CLI:

```bash
cilium install
cilium status --wait
cilium connectivity test
```

The last command deploys temporary pods and tests the network for real, so it takes a few minutes. If you work with GitOps, use the Helm chart and pin the version: value names change between minor releases.

## Look first, forbid later

Turn Hubble on before writing any policy. Writing rules from flows you've seen goes much better than writing them from memory.

```bash
cilium hubble enable --ui
cilium hubble port-forward &
hubble observe --namespace apps --follow
```

Each line says who talks to whom, on which port and with what verdict: `FORWARDED` or `DROPPED`. With `--verdict DROPPED` you keep only what was cut, which is what you'll be looking at most of the time.

## Shut the door and open just enough

A namespace with no policies allows everything. The sensible thing is to deny it all first, and the standard Kubernetes policy is enough for that:

```yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: default-deny
  namespace: apps
spec:
  podSelector: {}
  policyTypes:
    - Ingress
    - Egress
```

As soon as you apply it, pods can't even resolve names. Now suppose your `backend` only needs to reach an external API. The standard policy knows nothing about domains, so this is where Cilium's comes in:

```yaml
apiVersion: cilium.io/v2
kind: CiliumNetworkPolicy
metadata:
  name: backend-egress
  namespace: apps
spec:
  endpointSelector:
    matchLabels:
      app: backend
  egress:
    # 1) Allow DNS and let Cilium observe the answers
    - toEndpoints:
        - matchLabels:
            k8s:io.kubernetes.pod.namespace: kube-system
            k8s:k8s-app: kube-dns
      toPorts:
        - ports:
            - port: "53"
              protocol: ANY
          rules:
            dns:
              - matchPattern: "*"
    # 2) Egress to this domain only
    - toFQDNs:
        - matchName: "api.example.com"
      toPorts:
        - ports:
            - port: "443"
              protocol: TCP
```

The `rules.dns` block is the one people forget. Cilium learns the IPs behind `api.example.com` by reading DNS answers, and without that rule it has nowhere to get them from, so it drops everything. Keep in mind too that it filters on what DNS resolved, it doesn't look inside TLS.

## When something still doesn't get through

Reproduce the failure with `hubble observe --namespace apps --verdict DROPPED --follow` open in another terminal. The line that shows up is, literally, the rule you're missing. If the destination is `kube-dns`, you're missing the DNS rule; if it's an outside IP, an egress one.

If nothing odd shows up and the policy still doesn't do what you expect, check the labels with `kubectl get pod --show-labels -n apps`. An `endpointSelector` with a misspelt label selects no pods and doesn't complain either. The manifests above haven't been tried on a cluster; apply them to a test namespace first.

HTTP requests (method and path) only show up when there's an L7 rule on that port. The visibility annotations you'll find in old tutorials [were removed in Cilium 1.17](https://docs.cilium.io/en/stable/observability/visibility/). And an L7 rule doesn't just observe: it also restricts, and it sends the traffic through an Envoy proxy that adds latency. Put it where you really want to limit what can be requested.

## What I'd leave for later

Cilium can also [replace kube-proxy](https://docs.cilium.io/en/stable/network/kubernetes/kubeproxy-free/), and that's where the performance gain is, because it stops walking `iptables` rules one by one. I wouldn't do it on day one: you have to give it the real address of the API server and remove kube-proxy, and I'd rather change one thing at a time. If what you're after is mTLS or canary releases, look at the [service mesh](service_mesh.md) comparison first.

## Keep going

- [eBPF and Cilium in the docs](https://docs.frikiteam.es/en/doc/kubernetes/ebpf_cilium/), with kube-proxy replacement, L7 rules, Tetragon and eBPF tools for a standalone host
- [Kubernetes security](../cybersecurity/kubernetes_security.md), for standard policies and RBAC
