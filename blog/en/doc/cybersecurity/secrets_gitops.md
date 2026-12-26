---
title: "Passwords in a GitOps repository: who holds the key"
description: "SOPS, Sealed Secrets or External Secrets Operator depending on who has the key and what happens if it is lost, with your first encrypted secret step by step."
updated: 2026-12-26
---

Your whole cluster is described in Git and only the database password is missing. A Kubernetes `Secret` looks encrypted, but it is base64: anyone can read it. And once you commit it, deleting it later does not help, because it stays in the history.

There are three usual ways out. To choose, look at where the key ends up.

## Three places for the key

With [SOPS](https://getsops.io/), the key is yours. You encrypt the values in the YAML, the file goes to Git and whoever deploys needs the key. Nothing has to run in the cluster to read it, which is handy and also the risk: if the key leaks, the whole history can be read.

With [Sealed Secrets](https://github.com/bitnami/sealed-secrets), the cluster keeps the key. Anyone encrypts with the public key and only the controller decrypts. If you lose the cluster without a copy of that key, the files in the repository are worthless.

With [External Secrets Operator](https://external-secrets.io/), there is no secret in Git, only a reference to Vault or your cloud's manager, from which the operator copies it into the cluster.

If you already have a Vault or pay for a secrets manager, I would use External Secrets: rotation and auditing already live there. In a small team with none of that, Sealed Secrets, because nobody has to hand out private keys. For a homelab, SOPS with [age](https://github.com/FiloSottile/age).

## Your first secret with SOPS

Create the key and keep a copy off the machine, in your password manager for instance:

```bash
mkdir -p ~/.config/sops/age
age-keygen -o ~/.config/sops/age/keys.txt
export SOPS_AGE_KEY_FILE=~/.config/sops/age/keys.txt
```

The variable avoids surprises, because the path SOPS checks by default differs between Linux and macOS. `age-keygen` prints the public key, which starts with `age1`. Put it in a `.sops.yaml` at the root of the repository:

```yaml
creation_rules:
  - path_regex: \.secret\.yaml$
    encrypted_regex: ^(data|stringData)$
    age: age1tu_clave_publica
```

Now generate the manifest and encrypt it before doing anything with Git:

```bash
kubectl create secret generic db-credentials \
  --dry-run=client --from-literal=password=cambiame -o yaml > db.secret.yaml
sops encrypt --in-place db.secret.yaml
```

Open the file: names are readable and values are not. That way a review still shows which field changed. To edit it use `sops db.secret.yaml`, and to apply it by hand, `sops decrypt db.secret.yaml | kubectl apply -f -`.

Flux decrypts SOPS out of the box. ArgoCD does not: it needs a plugin such as [KSOPS](https://github.com/viaduct-ai/kustomize-sops) and the private key inside the `repo-server`, which becomes a very sensitive component.

## If you pick Sealed Secrets

Back up the controller's key the same day you install it:

```bash
kubectl get secret -n kube-system \
  -l sealedsecrets.bitnami.com/sealed-secrets-key \
  -o yaml > sealed-secrets-master.key
```

That file does not go to Git. The controller generates a new key every 30 days by default, so the backup has to be repeated, and it is worth restoring it on a test cluster now and then.

## What none of them fixes

All three options end in an ordinary `Secret` inside the cluster. Whoever can read Secrets there, reads them. RBAC and etcd encryption are still your job.

And if a password leaks, changing the encryption key is not enough. Change it in the database or in the service that uses it, because the old value is already out.

The commands have not been tried on a machine; rehearse them first with a made-up value.

## Where to go next

The [full comparison in the documentation](https://docs.frikiteam.es/en/doc/cybersecurity/secrets_gitops/) includes key rotation and the External Secrets manifests. To choose the store, [secrets management](gestion_secretos.md).
