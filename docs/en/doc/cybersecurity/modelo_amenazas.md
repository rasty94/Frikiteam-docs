---
title: "Threat Modeling"
description: "How to build a threat model for cloud and DevOps infrastructure using OWASP Top 10 and MITRE ATT&CK to prioritize risks."
tags: ['cybersecurity', 'devsecops']

updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: intermediate
category: Cybersecurity
status: published
estimated_time: 2 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Intermediate Linux"
---

## The problem

Hardening infrastructure without first thinking through what you are protecting and how it could be attacked leads to spending effort on flashy controls while the back door stays open. A threat model brings order before you touch a single rule: identifying assets, attack paths and priorities using frameworks like OWASP Top 10 and MITRE ATT&CK.

## Prerequisites

- Basic knowledge of cybersecurity (vulnerabilities, common attacks).
- Understanding of cloud environments (AWS, Azure, GCP) or on-premises infrastructure (Kubernetes, Docker).

## What Is a Threat Model?

A threat model is a structured process for identifying, quantifying and prioritizing potential threats to a system. It helps you understand what can go wrong and how to mitigate it before it happens.

### Key Components

- **Assets:** What to protect (data, services, infrastructure).
- **Threats:** What can harm the assets (hackers, malware, human error).
- **Vulnerabilities:** Weaknesses that enable threats.
- **Mitigations:** Controls to reduce risks.

## Common Threats in Infrastructure

### OWASP Top 10 (2025) Applied to Infrastructure

The current list is [the 2025 one](https://owasp.org/Top10/2025/). It is meant for web applications, so here it serves as a guide.

1. **Broken Access Control:** Unauthorized access to resources; since 2025 it includes SSRF.
2. **Security Misconfiguration:** Default or exposed configurations.
3. **Software Supply Chain Failures:** Compromised or vulnerable dependencies, pipelines or artifacts.
4. **Cryptographic Failures:** Weak or misconfigured encryption.
5. **Injection:** Attacks such as SQL injection in APIs or configs.
6. **Insecure Design:** Architectures with inherent security flaws.
7. **Authentication Failures:** Weak authentication.
8. **Software or Data Integrity Failures:** Manipulation of data or software.
9. **Security Logging and Alerting Failures:** Missing logs and alerts for detection.
10. **Mishandling of Exceptional Conditions:** Poorly handled errors and edge cases.

### MITRE ATT&CK for Infrastructure

Common tactics in cloud/K8s environments:

- **Reconnaissance:** Port scanning, service enumeration.
- **Initial Access:** Exploitation of exposed configs (e.g., public S3 buckets).
- **Execution:** Remote code execution in containers.
- **Persistence:** Backdoors in Docker images or K8s configs.
- **Privilege Escalation:** From user to root in pods.
- **Stealth and Defense Impairment** (formerly Defense Evasion): Hiding malware in ephemeral containers or disabling detection.

## How to Create a Threat Model

### Steps

1. **Define scope:** Diagram the architecture (use draw.io or Mermaid).
2. **Identify assets:** Sensitive data, APIs, databases.
3. **Enumerate threats:** Use STRIDE (Spoofing, Tampering, Repudiation, Information Disclosure, Denial of Service, Elevation of Privilege).
4. **Assess risks:** Probability vs impact.
5. **Define mitigations:** Technical controls and processes.

### Tools

- **Microsoft Threat Modeling Tool:** Free, guided.
- **OWASP Threat Dragon:** Open source, web-based.
- **Mermaid for diagrams:** Built into this documentation.

## Examples

### Simple threat diagram in K8s

```mermaid
graph TD
    A[User] --> B[API Server]
    B --> C[Pods]
    D[Hacker] --> E[Exploit vuln in API]
    E --> F[Cluster access]
    F --> G[Privilege escalation]
```

Mitigations: strict RBAC, Network Policies, admission controllers.

## References

- [OWASP Threat Modeling](https://owasp.org/www-community/Application_Threat_Modeling)
- [MITRE ATT&CK](https://attack.mitre.org/)
- [NIST SP 800-30: Risk Management](https://csrc.nist.gov/publications/detail/sp/800-30/rev-1/final)
- [Security Principles](principios_seguridad.md)
- [Zero Trust in Practice](zero_trust.md)
- [Incident Response: a practical playbook with TheHive and MISP](respuesta_incidentes.md)
- [Basic Pentesting: an ethical hacking methodology to audit your own infrastructure](pentesting_basico.md)
