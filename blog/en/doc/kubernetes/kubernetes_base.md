---
title: "Kubernetes from scratch: deploy an application and learn to see why it will not start"
description: "A Deployment, a Service and four commands to understand what Kubernetes does and where to look when something gets stuck."
updated: 2026-12-26
---

You have an application in a container and you start it with `docker run`. One night the process dies, or the machine reboots, and you find out because someone writes to you. You want something to watch it and bring it back up.

Docker restart policies already cover part of that on a single machine. Kubernetes goes further: you describe what you want to have running and it makes sure it stays that way, also spread across several servers. The price is learning a handful of pieces. Three are enough to start.

## Somewhere to try it

You do not need three servers to learn. [kind](https://kind.sigs.k8s.io/docs/user/quick-start/) builds a cluster inside Docker on your own computer:

```bash
kind create cluster
kubectl get nodes
```

`kubectl` is the client you use to talk to the cluster. When the node shows up as `Ready`, carry on.

## Pods, Deployments and Services

A **pod** is the unit Kubernetes runs: one or more containers sharing a network. You almost never create standalone pods, because if one is deleted or its node disappears, nobody replaces it.

Replacing them is the job of a **Deployment**. You tell it how many copies you want and with which image. Since those pods come and go with different names and IPs, you put a **Service** in front, which gives a stable address. Save this as `web.yaml`:

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: web
spec:
  replicas: 3
  selector:
    matchLabels:
      app: web
  template:
    metadata:
      labels:
        app: web
    spec:
      containers:
        - name: nginx
          image: nginx:stable
          ports:
            - containerPort: 80
---
apiVersion: v1
kind: Service
metadata:
  name: web
spec:
  selector:
    app: web
  ports:
    - port: 80
      targetPort: 80
```

Labels are what tie the pieces together. The Service sends traffic to the pods labelled `app: web`, and if you misspell that word you will see no error: there will simply be nobody behind it.

## Apply and look

```bash
kubectl apply -f web.yaml
kubectl get pods
kubectl port-forward service/web 8080:80
```

With the last command running, `http://localhost:8080` shows the Nginx page.

Now delete a pod with `kubectl delete pod <name>` and list them again. There will be three once more, one of them freshly created. That is the central idea: you do not give orders like "start a container", you declare a state and the cluster maintains it. To have five copies, change `replicas` in the file and apply it again. You can use `kubectl scale`, but then the file stops telling the truth.

The Service is not of type `LoadBalancer`, on purpose. That type needs someone to provide the load balancer, usually your cloud provider, and on a local cluster it will sit waiting. To publish HTTP for real you will look at Ingress or Gateway API later.

## When it does not start

The `STATUS` column of `kubectl get pods` tells you where to begin. `Pending` means the pod could not be placed, often for lack of CPU or memory. `ImagePullBackOff` means it cannot download the image: name, tag or credentials. `CrashLoopBackOff` means the container starts and crashes.

For the first two the explanation is in the events, at the end of `describe`. For the third, in what the container wrote before dying:

```bash
kubectl describe pod <name>
kubectl logs <name> --previous
```

When you are done, `kind delete cluster` removes everything.

The manifests and commands are untested on a machine; they have been reviewed against the documentation.

## Where to go next

The [Kubernetes page in the documentation](https://docs.frikiteam.es/en/doc/kubernetes/kubernetes_base/) goes over the cluster architecture and the concepts left out here. The next practical step is [probes](probes.md), and for a cluster at home, [k3s with Ingress and cert-manager](k3s_ingress_certmanager.md).
