---
title: "Modelo de Amenazas"
description: "Cómo construir un modelo de amenazas en infraestructura cloud y DevOps usando OWASP Top 10 y MITRE ATT&CK para priorizar riesgos."
tags: ['cybersecurity', 'devsecops']
updated: 2026-12-26
difficulty: intermediate
estimated_time: 2 min
category: Ciberseguridad
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Linux intermedio"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

## El problema

Asegurar una infraestructura sin haber pensado antes qué quieres proteger y quién podría atacarlo lleva a gastar tiempo en controles vistosos mientras la puerta de atrás sigue abierta. Un modelo de amenazas pone orden antes de tocar una sola regla: identifica activos, vectores de ataque y prioridades apoyándose en marcos como OWASP Top 10 y MITRE ATT&CK.

## Prerrequisitos

- Conocimientos básicos de ciberseguridad (vulnerabilidades, ataques comunes).
- Entendimiento de entornos cloud (AWS, Azure, GCP) o infraestructura on-prem (Kubernetes, Docker).

## ¿Qué es un Modelo de Amenazas?

Un modelo de amenazas es un proceso estructurado para identificar, cuantificar y priorizar amenazas potenciales a un sistema. Ayuda a entender qué puede salir mal y cómo mitigarlo antes de que ocurra.

### Componentes clave

- **Activos:** Qué proteger (datos, servicios, infraestructura).
- **Amenazas:** Qué puede dañar los activos (hackers, malware, errores humanos).
- **Vulnerabilidades:** Debilidades que permiten las amenazas.
- **Mitigaciones:** Controles para reducir riesgos.

## Amenazas Comunes en Infraestructura

### OWASP Top 10 (2025) aplicado a infraestructura

La lista vigente es la [de 2025](https://owasp.org/Top10/2025/). Está pensada para aplicaciones web, así que aquí se usa como guía.

1. **Broken Access Control:** Acceso no autorizado a recursos; desde 2025 incluye SSRF.
2. **Security Misconfiguration:** Configs por defecto o expuestas.
3. **Software Supply Chain Failures:** Dependencias, pipelines o artefactos comprometidos o vulnerables.
4. **Cryptographic Failures:** Encriptación débil o mal configurada.
5. **Injection:** Ataques como SQL injection en APIs o configs.
6. **Insecure Design:** Arquitecturas con fallos de seguridad inherentes.
7. **Authentication Failures:** Autenticación débil.
8. **Software or Data Integrity Failures:** Manipulación de datos o software.
9. **Security Logging and Alerting Failures:** Falta de logs y alertas para detectar.
10. **Mishandling of Exceptional Conditions:** Errores y casos límite mal gestionados.

### MITRE ATT&CK para Infra

Tácticas comunes en entornos cloud/K8s:

- **Reconnaissance:** Escaneo de puertos, enumeración de servicios.
- **Initial Access:** Explotación de configs expuestas (ej. S3 buckets públicos).
- **Execution:** Ejecución de código remoto en contenedores.
- **Persistence:** Backdoors en imágenes Docker o configs K8s.
- **Privilege Escalation:** De user a root en pods.
- **Stealth y Defense Impairment** (antes Defense Evasion): Ocultar malware en contenedores efímeros o desactivar la detección.

## Cómo Crear un Modelo de Amenazas

### Pasos

1. **Definir alcance:** Diagramar la arquitectura (usar draw.io o Mermaid).
2. **Identificar activos:** Datos sensibles, APIs, bases de datos.
3. **Enumerar amenazas:** Usar STRIDE (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege).
4. **Evaluar riesgos:** Probabilidad vs impacto.
5. **Definir mitigaciones:** Controles técnicos y procesos.

### Herramientas

- **Microsoft Threat Modeling Tool:** Gratuito, guiado.
- **OWASP Threat Dragon:** Open-source, basado en web.
- **Mermaid para diagramas:** Integrado en esta documentación.

## Ejemplos

### Diagrama simple de amenazas en K8s

```mermaid
graph TD
    A[Usuario] --> B[API Server]
    B --> C[Pods]
    D[Hacker] --> E[Explotar vuln en API]
    E --> F[Acceso a cluster]
    F --> G[Escalada de privilegios]
```

Mitigaciones: RBAC estricto, Network Policies, admission controllers.

## Referencias

- [OWASP Threat Modeling](https://owasp.org/www-community/Application_Threat_Modeling)
- [MITRE ATT&CK](https://attack.mitre.org/)
- [NIST SP 800-30: Risk Management](https://csrc.nist.gov/publications/detail/sp/800-30/rev-1/final)
- [Principios de Seguridad](principios_seguridad.md)
- [Zero Trust en Práctica](zero_trust.md)
- [Respuesta a Incidentes: playbook práctico con TheHive y MISP](respuesta_incidentes.md)
- [Pentesting Básico: metodología de ethical hacking para auditar tu propia infraestructura](pentesting_basico.md)