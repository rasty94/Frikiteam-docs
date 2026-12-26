---
title: "Where to keep your deployment passwords: Secrets, Vault or your cloud's manager"
description: "What a Kubernetes Secret really protects, when Vault or AWS Secrets Manager pays off and what to do if a key already ended up in Git."
updated: 2026-12-26
---

The database password is in a `.env`, the `.env` is on two people's laptops and, since a rushed commit, also in Git. Everything works, which is why nobody touches it.

There are several answers for getting it out of there. The right one depends on where your things run and how much you are willing to maintain.

## If it already reached Git

Change the password. Deleting the file in a new commit leaves it in the history, and rewriting the history doesn't remove copies already cloned. The first thing is for that key to stop working; the cleanup comes later.

## A Kubernetes Secret encrypts nothing on its own

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-secret
type: Opaque
data:
  username: YWRtaW4=
  password: c2VjcmV0
```

Those values are base64, which `base64 -d` undoes. Besides, [by default they are stored unencrypted in etcd](https://kubernetes.io/docs/concepts/configuration/secret/). They are still useful, because it is how a pod receives credentials, but you have to do two things: enable [encryption at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) and limit with RBAC who can read them. And a manifest like the one above never goes into the repository.

## When I put something in front

If everything is on AWS, I would use Secrets Manager. You have nothing to maintain, access is controlled with IAM, it can rotate database credentials and CloudTrail records who asked for what. In exchange you pay per use and it ties you to that provider. Azure and Google have their equivalents.

```bash
aws secretsmanager get-secret-value --secret-id my-secret
```

If you spread workloads across your own hardware and several clouds, or want database credentials generated for each client that expire on their own, that is where Vault comes in. It is a lot more than a store, and also a lot more work: you have to initialize it, unseal it after every restart (or set up auto-unseal), back it up and upgrade it. Since version 1.15 it ships under the [BSL 1.1 license](https://github.com/hashicorp/vault/blob/main/LICENSE), so it is no longer open source.

To poke around, development mode is enough: it keeps everything in memory and runs without TLS. Start it in one terminal:

```bash
vault server -dev
```

And in another:

```bash
export VAULT_ADDR='http://127.0.0.1:8200'
vault kv put secret/myapp db_password="supersecret"
vault kv get secret/myapp
```

For a small cluster with no team to look after that, I wouldn't set up Vault. Encrypting the secrets and keeping them in Git, with SOPS or Sealed Secrets, is much less to do.

## How the secret reaches the application

With Vault or a cloud manager your code doesn't need to learn their API. [External Secrets Operator](https://external-secrets.io/) reads the value outside and creates an ordinary Secret in the cluster, which the application consumes as usual. Vault also has its own operator, Vault Secrets Operator.

Keep in mind that the copy is still a Kubernetes Secret, so the encryption at rest and RBAC from before are still needed. And if you rotate a key, an environment variable doesn't update in a pod that is already running: you will have to restart it or read the secret from a mounted file.

What no tool solves is the inventory. Before choosing, write down which secrets you have, who uses them and how each one is changed. If there is one you don't know how to change without stopping the service, start with that one.

The commands have not been tested on a machine; they were checked against the documentation.

## Where to go next

If you deploy with GitOps, read [secrets in GitOps with SOPS, Sealed Secrets and ESO](secrets_gitops.md). The full comparison is on the [secrets management page](https://docs.frikiteam.es/en/doc/cybersecurity/gestion_secretos/).
