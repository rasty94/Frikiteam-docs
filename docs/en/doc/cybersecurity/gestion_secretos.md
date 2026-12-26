---
title: Secrets Management
description: "How to manage secrets in DevOps without committing credentials to Git: Vault, SOPS, encrypted variables and safe rotation."
tags: ['cybersecurity', 'secrets', 'kubernetes', 'devops']
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: intermediate
category: Cybersecurity
status: published
estimated_time: 5 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Intermediate Linux"
---

## Overview

This guide compares secrets management options in DevOps: HashiCorp Vault, AWS Secrets Manager, and Kubernetes Secrets. It explains when to use each and the main best practices.

## Prerequisites

- Basic Kubernetes and cloud (AWS/Azure/GCP) knowledge.
- Understanding of encryption and authentication fundamentals.

## Main Solutions

### HashiCorp Vault

Vault is a central secrets manager with encryption, auditing, and automatic rotation. Since version 1.15 it is licensed under [BSL 1.1](https://github.com/hashicorp/vault/blob/main/LICENSE), which is no longer open source.

#### Features
- **Secret engines:** KV, databases, cloud providers.
- **Auth methods:** LDAP, JWT, certificates, cloud IAM.
- **Encryption:** In transit and at rest with rotating keys.
- **Auditing:** Detailed access logs.

#### Installation

```bash
helm repo add hashicorp https://helm.releases.hashicorp.com
helm install vault hashicorp/vault

wget https://releases.hashicorp.com/vault/2.2.3/vault_2.2.3_linux_amd64.zip
unzip vault_*.zip
sudo mv vault /usr/local/bin/
```

#### Basic Usage

```bash
# Test server: in memory, no TLS. Leave it running and use another terminal
vault server -dev
export VAULT_ADDR='http://127.0.0.1:8200'
vault kv put secret/myapp db_password="supersecret"
vault kv get secret/myapp
```

#### K8s Integration

```yaml
apiVersion: secrets.hashicorp.com/v1beta1
kind: VaultStaticSecret
metadata:
  name: my-secret
spec:
  vaultAuthRef: vault-auth
  mount: secret
  type: kv-v2
  path: myapp
  destination:
    create: true
    name: my-secret
```

### AWS Secrets Manager

Managed AWS service for storing and rotating secrets.

#### Features
- **Native integration:** Lambda, RDS, ECS.
- **Automatic rotation:** Databases and credentials.
- **Encryption:** Backed by KMS.
- **Access:** IAM policies.

#### Usage

```bash
aws secretsmanager create-secret --name my-secret --secret-string '{"username":"admin","password":"secret"}'
```

```python
import boto3
client = boto3.client('secretsmanager')
secret = client.get_secret_value(SecretId='my-secret')
```

### Kubernetes Secrets

Native K8s resource for sensitive data.

#### Types
- **Opaque:** Arbitrary data.
- **TLS:** Certificates.
- **Docker-registry:** Registry credentials.

#### Limitations
- Not encrypted at rest in etcd by default.
- Access via RBAC, but limited auditing.
- Enable [encryption at rest](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) and restrict who can read them with RBAC, or use an external manager.

#### Example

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

## Comparison

| Aspect | Vault | AWS Secrets Manager | K8s Secrets |
|--------|-------|---------------------|-------------|
| Cost | Free Community edition (BSL) | Pay-per-use | Free |
| Scalability | High | High | Medium |
| Cloud integration | Good | Excellent (AWS) | Good |
| Auditing | Advanced | Via CloudTrail | Limited |
| Complexity | High | Low | Medium |

## Best Practices

- **Least privilege:** Scope access tightly.
- **Rotation:** Automate secret rotation.
- **Monitoring:** Alert on unusual access.
- **Backup:** Have a recovery plan.
- **Avoid Git:** Never commit secrets; use External Secrets Operator or similar.

## Architecture Example (External Secrets)

```mermaid
graph TD
    C[Vault/AWS SM] --> B[External Secrets Operator]
    B --> E[K8s Secret]
    E --> A[App]
```

## References

- [HashiCorp Vault](https://www.vaultproject.io/)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/)
- [Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/)
- [External Secrets Operator](https://external-secrets.io/)
- [Secrets in GitOps: SOPS, Sealed Secrets and External Secrets Operator](secrets_gitops.md)
- [Docker — Security: hardening, secrets and scanning](../docker/docker_security.md)
