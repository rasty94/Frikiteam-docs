---
title: "Gestión de Secretos"
description: "Cómo gestionar secretos en DevOps sin subir credenciales a Git: Vault, SOPS, variables cifradas y rotación segura."
tags: ['cybersecurity', 'secrets', 'kubernetes', 'devops']
updated: 2027-01-01
difficulty: intermediate
estimated_time: 5 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Linux intermedio"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

## Resumen

Esta guía compara soluciones para gestión de secretos en entornos DevOps: HashiCorp Vault, AWS Secrets Manager y Kubernetes Secrets. Explica cuándo usar cada uno y mejores prácticas para seguridad.

## Prerrequisitos

- Conocimientos básicos de Kubernetes y cloud providers (AWS/Azure/GCP).
- Entendimiento de conceptos de encriptación y autenticación.

## Soluciones Principales

### HashiCorp Vault

Vault es una herramienta de gestión centralizada de secretos, con encriptación, auditoría y rotación automática. Desde la versión 1.15 su licencia es [BSL 1.1](https://github.com/hashicorp/vault/blob/main/LICENSE), que ya no es open source.

#### Características

- **Motores de secretos:** KV, databases, cloud providers.
- **Autenticación:** LDAP, JWT, certificates, cloud IAM.
- **Encriptación:** En tránsito y at-rest con claves rotativas.
- **Auditoría:** Logs detallados de acceso.

#### Instalación

```bash
# Usando Helm en Kubernetes
helm repo add hashicorp https://helm.releases.hashicorp.com
helm install vault hashicorp/vault

# O binario
wget https://releases.hashicorp.com/vault/2.2.3/vault_2.2.3_linux_amd64.zip
unzip vault_*.zip
sudo mv vault /usr/local/bin/
```

#### Uso Básico

```bash
# Servidor de pruebas: en memoria y sin TLS. Déjalo corriendo y usa otra terminal
vault server -dev
export VAULT_ADDR='http://127.0.0.1:8200'

# Almacenar secreto
vault kv put secret/myapp db_password="supersecret"

# Leer secreto
vault kv get secret/myapp
```

#### Integración con K8s

```yaml
# vault-secrets-operator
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

Servicio gestionado de AWS para almacenar y rotar secretos.

#### Características

- **Integración nativa:** Con Lambda, RDS, ECS.
- **Rotación automática:** Para bases de datos y credenciales.
- **Encriptación:** Usando KMS.
- **Acceso:** IAM policies.

#### Uso

```bash
# CLI
aws secretsmanager create-secret --name my-secret --secret-string '{"username":"admin","password":"secret"}'
```

```python
# SDK (Python)
import boto3
client = boto3.client('secretsmanager')
response = client.get_secret_value(SecretId='my-secret')
```

### Kubernetes Secrets

Mecanismo nativo de K8s para almacenar datos sensibles.

#### Tipos

- **Opaque:** Datos arbitrarios.
- **TLS:** Certificados.
- **Docker-registry:** Credenciales de registry.

#### Limitaciones

- No encriptados por defecto (etcd).
- Acceso vía RBAC, pero no auditoría avanzada.
- Activa el [cifrado en reposo](https://kubernetes.io/docs/tasks/administer-cluster/encrypt-data/) y limita por RBAC quién los lee, o usa un gestor externo.

#### Ejemplo

```yaml
apiVersion: v1
kind: Secret
metadata:
  name: my-secret
type: Opaque
data:
  username: YWRtaW4=  # base64 encoded
  password: c2VjcmV0
```

#### Mejores Prácticas

- Usar `external-secrets-operator` para integrar con Vault/AWS.
- No almacenar secretos en Git.
- Rotar periódicamente.

## Comparativa

| Aspecto | Vault | AWS Secrets Manager | K8s Secrets |
|---------|-------|---------------------|-------------|
| Costo | Community sin coste (BSL) | Pay-per-use | Gratuito |
| Escalabilidad | Alta | Alta | Media |
| Integración Cloud | Buena | Excelente (AWS) | Buena |
| Auditoría | Avanzada | Con CloudTrail | Limitada |
| Complejidad | Alta | Baja | Media |

## Mejores Prácticas Generales

- **Principio de Least Privilege:** Solo acceso necesario.
- **Rotación:** Automatizar rotación de secretos.
- **Monitoreo:** Alertas en accesos no autorizados.
- **Backup:** Plan de recuperación de secretos.

## Ejemplos de Arquitectura

### Patrón con External Secrets

```mermaid
graph TD
    C[Vault/AWS SM] --> B[External Secrets Operator]
    B --> E[K8s Secret]
    E --> A[App]
```

## Referencias

- [HashiCorp Vault](https://www.vaultproject.io/)
- [AWS Secrets Manager](https://docs.aws.amazon.com/secretsmanager/)
- [Kubernetes Secrets](https://kubernetes.io/docs/concepts/configuration/secret/)
- [External Secrets Operator](https://external-secrets.io/)
- [Secretos en GitOps: SOPS, Sealed Secrets y External Secrets Operator](secrets_gitops.md)
- [Docker — Seguridad: hardening, secretos y escaneo](../docker/docker_security.md)