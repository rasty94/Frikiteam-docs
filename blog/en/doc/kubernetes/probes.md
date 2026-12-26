---
title: "Kubernetes probes: do not let a slow start turn into a restart loop"
description: "What question each probe asks, how to tune the timings and why liveness should not check the database."
updated: 2026-12-26
---

You deploy a new version and the pod goes into a loop: it starts, restarts, starts again. The logs show no failure, only an application that was still loading when it got killed. The culprit is a health check that was in more of a hurry than the application.

Kubernetes has three checks and each one answers a different question. Mixing them up is what produces these loops.

## Three questions

**Readiness** asks whether the container can receive traffic right now. If the answer is no, the pod leaves the Service endpoints and nothing else happens: it stays alive and comes back when it responds.

**Liveness** asks whether it is hopelessly stuck. If the answer is no, the kubelet kills the container and restarts it. This is the dangerous one.

[**Startup**](https://kubernetes.io/docs/concepts/workloads/pods/probes/) asks whether it has finished starting. Until it says yes, the other two do not run.

## All three together

```yaml
containers:
  - name: mi-app
    image: registry.example.com/mi-app:1.0
    startupProbe:
      httpGet:
        path: /health
        port: 8080
      periodSeconds: 5
      failureThreshold: 30
    livenessProbe:
      httpGet:
        path: /health
        port: 8080
      periodSeconds: 10
      timeoutSeconds: 3
      failureThreshold: 3
    readinessProbe:
      httpGet:
        path: /ready
        port: 8080
      periodSeconds: 10
      timeoutSeconds: 3
      failureThreshold: 2
```

The startup time you tolerate is `periodSeconds` times `failureThreshold`: here, 150 seconds. If the application starts sooner, liveness begins sooner.

Many people solve slow starts with a large `initialDelaySeconds` on liveness. It works, but it is a fixed bet: too short and you get the loop, too long and a hung container takes longer to be detected. I would use startup.

Watch the defaults. If you set nothing, `timeoutSeconds` is 1 second, and a busy application can take longer than that without being broken.

If your service does not speak HTTP, you have `tcpSocket`, which is happy as long as the port accepts the connection, and `exec`, which runs a command inside the container and expects exit code 0.

## What liveness should not check

It is tempting to have `/health` check the database, because then the check is "real". Think about what happens when the database goes down for five minutes: every pod fails liveness, Kubernetes restarts them all and, when the database returns, it meets a stampede of startups. Restarting your application does not fix the database.

Liveness should look only at the process itself. The [documentation warns](https://kubernetes.io/docs/concepts/workloads/pods/probes/) that a badly designed liveness probe can cause cascading failures.

Dependencies, if anywhere, go in readiness, and with care. If all replicas depend on the same thing, they will all leave the Service at once and the user will not even get your error page. For a shared dependency it is usually better to stay in service and return a clear error.

## When it is already failing

Start with the events, which say which probe fails and with what response, and with the logs of the previous container, the one that died:

```bash
kubectl describe pod <pod>
kubectl logs <pod> --previous
```

To test the endpoint by hand without relying on the image shipping `curl`:

```bash
kubectl port-forward pod/<pod> 8080:8080
curl -v http://localhost:8080/health
```

If the pod is in `CrashLoopBackOff` and the events mention no probe, leave the timings alone: the application is crashing by itself.

Untested on a cluster: checked against the Kubernetes documentation.

## Where to go next

The [probes page in the documentation](https://docs.frikiteam.es/en/doc/kubernetes/probes/) has the table of common problems. If you are still putting together your first deployment, start with [Kubernetes from scratch](kubernetes_base.md).
