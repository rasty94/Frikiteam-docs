---
title: "Monitoreo de Seguridad"
description: "Monitorización de seguridad en tiempo de ejecución con Falco en Kubernetes y Wazuh como SIEM, con reglas y alertas prácticas."
tags: ['cybersecurity', 'monitoring', 'siem']
updated: 2026-12-26
difficulty: intermediate
estimated_time: 10 min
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

Los logs de aplicación te dicen cuándo devuelve un 500 un servicio, pero rara vez te avisan si alguien abre una shell dentro de un contenedor, modifica `/etc/passwd` o lee secretos inesperados en caliente. Para ver eso necesitas monitorización de seguridad en tiempo de ejecución: aquí vemos cómo combinar Falco en Kubernetes con Wazuh como SIEM para detectar anomalías y alertar a tiempo.

## Prerrequisitos

- Conocimientos básicos de Kubernetes y Linux.
- Acceso a cluster K8s o servidor Linux.
- Familiaridad con herramientas de monitoreo (Prometheus, Grafana).

## Falco

Herramienta de runtime security para Kubernetes, detecta anomalías y amenazas basadas en reglas.

#### Características

- **Detección:** Basada en eBPF, monitorea syscalls y eventos de K8s.
- **Reglas:** YAML configurables para definir comportamientos sospechosos.
- **Integración:** Con Prometheus, Elasticsearch, Slack.

#### Instalación en Kubernetes

```bash
# Usando Helm
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install falco falcosecurity/falco --namespace falco --create-namespace

# Verificar
kubectl get pods -n falco
```

#### Reglas Básicas

```yaml
# /etc/falco/rules.d/propias.yaml (en Helm: valor customRules)
- list: trusted_ips
  items: ['"10.0.0.10"']

- rule: Unexpected network connection
  desc: Detect unexpected outbound connection
  condition: outbound and not (fd.sip in (trusted_ips))
  output: Unexpected outbound connection (command=%proc.cmdline connection=%fd.name)
  priority: WARNING

- rule: Shell spawned by unusual process
  desc: Detect shell spawned by unusual parent
  condition: spawned_process and proc.name = bash and proc.pname != sshd
  output: Shell spawned by unusual process (parent=%proc.pname cmdline=%proc.cmdline)
  priority: WARNING
```

#### Reglas Personalizadas

```yaml
- rule: Suspicious file access
  desc: Access to sensitive files
  condition: open_read and (fd.name pmatch (/etc/shadow, /etc/passwd))
  output: Suspicious file access (file=%fd.name user=%user.name command=%proc.cmdline)
  priority: CRITICAL
```

#### Integración con Alertmanager

Falco no tiene salida propia para Alertmanager: se usa [Falcosidekick](https://github.com/falcosecurity/falcosidekick), que viene como dependencia del chart.

```bash
helm upgrade falco falcosecurity/falco --namespace falco --reuse-values \
  --set falcosidekick.enabled=true \
  --set falcosidekick.config.alertmanager.hostport=http://alertmanager:9093
```

## Wazuh

Plataforma open-source para XDR (Extended Detection and Response), incluye SIEM, EDR y gestión de vulnerabilidades.

#### Componentes

- **Manager:** Servidor central.
- **Agents:** Instalados en endpoints.
- **API:** Para integración.

#### Instalación

```bash
# Script automático
# Rama 4.14. Wazuh 5.0 cambia el formato de reglas y la configuración
curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
bash wazuh-install.sh -a

# Acceder a interfaz
# https://wazuh-server (usuario: admin, password: generado)
```

#### Configuración de Agentes

```bash
# En servidor a monitorear
# Antes, añade el repositorio de Wazuh: https://documentation.wazuh.com/4.14/installation-guide/wazuh-agent/wazuh-agent-package-linux.html
WAZUH_MANAGER="wazuh-server-ip" apt install wazuh-agent
systemctl enable wazuh-agent
systemctl start wazuh-agent

# Registrar agente
/var/ossec/bin/agent-auth -m wazuh-server-ip
systemctl restart wazuh-agent
```

#### Reglas y Alertas

```xml
<!-- /var/ossec/etc/rules/local_rules.xml -->
<group name="syslog,sshd,">
  <rule id="100001" level="5">
    <if_sid>5716</if_sid>
    <match>Failed password</match>
    <description>SSH authentication failed.</description>
  </rule>
</group>
```

#### Dashboards

El Wazuh dashboard trae paneles para visualizar:
- Alertas de seguridad
- Estado de agentes
- Vulnerabilidades
- Integridad de archivos

## Integración con Stack de Monitoreo

### Prometheus + Grafana

```yaml
# Métricas de Falco: helm upgrade ... --set metrics.enabled=true
scrape_configs:
  - job_name: 'falco'
    static_configs:
      - targets: ['falco-metrics.falco.svc:8765']
```

### Alertas en Slack

```yaml
# alertmanager.yml
route:
  group_by: ['alertname']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 1h
  receiver: 'slack'
receivers:
- name: 'slack'
  slack_configs:
  - api_url: 'https://hooks.slack.com/services/...'
    channel: '#security'
```

## Mejores Prácticas

- **Reglas Específicas:** Personalizar reglas para el entorno, evitar falsos positivos.
- **Segmentación:** Monitorear diferentes zonas (DMZ, internal, cloud).
- **Correlación:** Usar SIEM para correlacionar eventos.
- **Respuesta:** Definir playbooks para alertas críticas.
- **Mantenimiento:** Actualizar firmas y reglas regularmente.

## Ejemplos de Detección

### Falco: Detección de Crypto Mining

```yaml
- rule: Crypto mining detection
  desc: Detect crypto mining activity
  condition: (spawned_process and (proc.cmdline contains "xmrig" or proc.cmdline contains "minerd"))
  output: Crypto mining process detected (command=%proc.cmdline user=%user.name)
  priority: CRITICAL
```

### Wazuh: Detección de Rootkits

Wazuh trae su propio módulo de detección de rootkits ([rootcheck](https://documentation.wazuh.com/4.14/user-manual/capabilities/malware-detection/index.html)) y sus reglas; no hace falta escribir una.

## Troubleshooting

```bash
# Ver logs de Falco
kubectl logs -n falco daemonset/falco -c falco

# Ver estado de agentes Wazuh
/var/ossec/bin/agent_control -l

# Ver alertas en tiempo real
tail -f /var/ossec/logs/alerts/alerts.log
```

## Referencias

- [Falco Documentation](https://falco.org/docs/)
- [Falco: detección en tiempo de ejecución](falco.md)
- [Wazuh Documentation](https://documentation.wazuh.com/)
- [CNCF Falco](https://github.com/falcosecurity/falco)
- [Observabilidad: Centralización de Logs con Wazuh](../monitoring/wazuh_logs.md)
- [Respuesta a Incidentes: playbook práctico con TheHive y MISP](respuesta_incidentes.md)
- [Stack Completo de Observabilidad](../monitoring/observability_stack.md)
- [Forense digital en Linux: evidencias, memoria y línea temporal](forense_digital.md)