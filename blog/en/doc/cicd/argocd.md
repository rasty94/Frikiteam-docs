---
title: "Change Git and the cluster obeys: your first application in Argo CD"
description: "Install Argo CD, point it at a repository and understand what it deletes and what it reverts before turning on automated sync."
updated: 2026-12-26
---

Someone ran `kubectl apply` from their laptop, someone else edited a Deployment by hand during an incident, and the manifest repository no longer looks like what is running. Nobody knows which of the two versions is the right one.

Argo CD closes that gap. It lives inside the cluster, reads a Git repository, compares it with what is there and makes them match. Changing production becomes merging a commit.

## Install it

```bash
kubectl create namespace argocd
kubectl apply -n argocd --server-side --force-conflicts \
  -f https://raw.githubusercontent.com/argoproj/argo-cd/v3.6.7/manifests/install.yaml
```

`--server-side` is needed because some Argo CD definitions are too large for a normal `apply`, as its [installation guide](https://argo-cd.readthedocs.io/en/stable/getting_started/) explains. 3.6.7 is the latest release as of 26 December 2026; always pin a version instead of following `stable`.

To get in, open a tunnel and fetch the initial password of the `admin` user:

```bash
kubectl port-forward svc/argocd-server -n argocd 8080:443
kubectl -n argocd get secret argocd-initial-admin-secret \
  -o jsonpath="{.data.password}" | base64 -d
```

The interface is at `https://localhost:8080`, with its own certificate that the browser will not know. Change the password and delete that Secret.

## Tell it what to deploy

An `Application` joins a source in Git with a destination in the cluster. Save it as `app.yaml`:

```yaml
apiVersion: argoproj.io/v1alpha1
kind: Application
metadata:
  name: my-app
  namespace: argocd
spec:
  project: default
  source:
    repoURL: https://github.com/myorg/gitops-repo
    targetRevision: main
    path: overlays/prod
  destination:
    server: https://kubernetes.default.svc
    namespace: prod
  syncPolicy:
    syncOptions:
      - CreateNamespace=true
```

Apply it with `kubectl apply -f app.yaml`. If the repository is private, you have to register its credentials in Argo CD first.

As it stands, it touches nothing on its own. The application shows up as `OutOfSync`, you can look at the differences and press `Sync`. I would do it this way the first few times, especially if you are adopting something that is already running: that diff view shows you how far the cluster had drifted from Git.

## Let it off the leash

When the differences stop surprising you, add `automated` inside `syncPolicy`:

```yaml
  syncPolicy:
    automated:
      prune: true
      selfHeal: true
    syncOptions:
      - CreateNamespace=true
```

It is worth knowing what each line grants, because by default [automated sync is cautious](https://argo-cd.readthedocs.io/en/stable/user-guide/auto_sync/). `prune` lets it delete from the cluster whatever disappears from Git. A file removed or moved by mistake becomes a deleted resource, so protect `main` with reviews. `selfHeal` reverts whatever someone changes by hand. That `kubectl edit` in the small hours will last a few seconds, and the team needs to know before the next incident.

Rolling back changes too: with automated sync enabled you cannot use Argo CD's rollback. You undo with `git revert`, which also leaves a record of what happened.

Argo CD checks the repository every few minutes. If the wait bothers you, a webhook from your Git server to `/api/webhook` tells it right away; protect it with a secret if the instance is public.

## Before adding the second one

The `default` project allows deploying from any repository to any namespace. For several teams or environments, create an `AppProject` that limits sources and destinations. And do not keep secrets in plain text in that repository: decide how you are going to [encrypt them or bring them from outside](../cybersecurity/secrets_gitops.md) before you need the first one.

These manifests are checked against the documentation and have not been tested on a cluster. Start with one you can break.

## Where to go next

The folder layout with bases and overlays, projects and common failures are on the [Argo CD page of the documentation](https://docs.frikiteam.es/en/doc/cicd/argocd/).
