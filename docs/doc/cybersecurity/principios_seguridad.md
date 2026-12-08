---
title: "Principios de Seguridad"
description: "Defense in Depth, Zero Trust y Least Privilege aplicados a infraestructura real: ejemplos concretos en Docker y Kubernetes."
tags: ['cybersecurity', 'best-practices', 'hardening', 'zero-trust']
updated: 2026-11-23
difficulty: intermediate
estimated_time: 2 min
category: Ciberseguridad
status: published
last_reviewed: 2026-11-23
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Linux intermedio"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

## El problema

Confiar la seguridad de una plataforma a un único firewall perimetral o a una contraseña fuerte funciona hasta que esa sola capa cae. Cuando ocurre un fallo de configuración o una vulnerabilidad en un servicio, el daño depende de cuántas barreras más tenga delante el atacante. Aquí repasamos los tres principios que evitan que un incidente menor se convierta en compromiso total —Defense in Depth, Zero Trust y Least Privilege— aterrizados en Docker y Kubernetes.

## Prerrequisitos

- Conocimientos básicos de contenedores (Docker) y orquestación (Kubernetes).
- Entendimiento de conceptos de red y autenticación.

## Defense in Depth

### Concepto

Defense in Depth (DiD) es una estrategia de seguridad en capas: si una capa falla, otras la protegen. No depender de un solo control de seguridad.

### Aplicación en Infraestructura

- **Capa de Red:** Firewalls, VPNs, segmentación.
- **Capa de Host:** Hardening de OS, SELinux/AppArmor.
- **Capa de Aplicación:** Autenticación, encriptación.
- **Capa de Datos:** Encriptación at-rest y in-transit.

### Ejemplo en Kubernetes

- Red: Network Policies para aislar namespaces.
- Host: Pod Security Standards para restringir capabilities.
- App: RBAC para acceso a APIs.
- Datos: Secrets encriptados con KMS.

## Zero Trust

### Concepto

Zero Trust asume que ninguna entidad (usuario, dispositivo, aplicación) es confiable por defecto. Verificar todo acceso continuamente, sin confianza implícita.

### Principios clave

- **Verify explicitly:** Autenticar y autorizar cada request.
- **Least privilege access:** Solo acceso necesario.
- **Assume breach:** Monitorear y responder a anomalías.

### Aplicación en DevOps

- **Acceso a clusters:** Autenticación fuerte (OIDC, certificados), no IPs confiables.
- **Microservicios:** mTLS entre servicios.
- **CI/CD:** Pipelines que verifican integridad de artefactos.

### Ejemplo en Docker/K8s

- Usar Istio para service mesh con mTLS.
- Integrar OPA/Gatekeeper para políticas de acceso.
- Monitoreo con Falco para detectar accesos anómalos.

## Least Privilege

### Concepto

Least Privilege (PoLP) significa otorgar solo los permisos mínimos necesarios para realizar una tarea. Reduce el impacto de compromisos.

### Aplicación

- **Usuarios:** Roles específicos, no admin global.
- **Aplicaciones:** Capabilities limitadas en contenedores.
- **Redes:** Reglas de firewall restrictivas.

### Ejemplo en Kubernetes

- RBAC: Roles por namespace, no cluster-admin.
- Service Accounts: Con permisos mínimos para pods.
- Pod Security Context: No privileged containers.

## Implementación Práctica

### Checklist para Aplicar Principios

- [ ] Revisar arquitectura: Identificar capas y puntos de confianza.
- [ ] Configurar autenticación: OIDC/JWT en lugar de passwords.
- [ ] Aplicar segmentación: Namespaces en K8s, redes overlay.
- [ ] Monitorear: Logs y métricas de seguridad.
- [ ] Auditar regularmente: Revisar permisos y configs.

### Herramientas

- **Kubernetes:** RBAC, Network Policies, Pod Security Admission.
- **Docker:** User namespaces, seccomp profiles.
- **General:** OPA (Open Policy Agent) para políticas.

## Beneficios

- Mayor resiliencia a ataques.
- Reducción de superficie de ataque.
- Cumplimiento con estándares (NIST, ISO 27001).

## Referencias

- [NIST Zero Trust Architecture](https://csrc.nist.gov/publications/detail/sp/800-207/final)
- [Kubernetes Security Best Practices](https://kubernetes.io/docs/concepts/security/)
- [Docker Security](https://docs.docker.com/engine/security/)
- [Zero Trust en Práctica](zero_trust.md)
- [Modelo de Amenazas](modelo_amenazas.md)
- [Hardening de Servidores Linux](hardening_linux.md)
- [Autenticación y Autorización](autenticacion_autorizacion.md)
- [Firewall y Seguridad de Red](firewall_red.md)
