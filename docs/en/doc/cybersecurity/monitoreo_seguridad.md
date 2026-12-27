---
title: "Security Monitoring"
description: "Runtime security monitoring with Falco on Kubernetes and Wazuh as a SIEM, including practical rules and alerting."
tags: ['cybersecurity', 'monitoring', 'siem']

updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: intermediate
category: Cybersecurity
status: published
estimated_time: 10 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Intermediate Linux"
---

## The problem

Application logs tell you when a service returns HTTP 500, but they rarely warn you when someone spawns a shell inside a container, edits `/etc/passwd` or reads unexpected secrets at runtime. Catching that requires runtime security monitoring: here we combine Falco on Kubernetes with Wazuh as a SIEM to spot anomalies and alert early.

## Prerequisites

- Basic knowledge of Kubernetes and Linux.
- Access to a K8s cluster or a Linux server.
- Familiarity with monitoring tools (Prometheus, Grafana).

## Falco

Runtime security tool for Kubernetes that detects anomalies and threats based on rules.

#### Features

- **Detection:** Based on eBPF, monitors syscalls and K8s events.
- **Rules:** Configurable YAML to define suspicious behaviors.
- **Integration:** With Prometheus, Elasticsearch, Slack.

#### Installation on Kubernetes

```bash
# Using Helm
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install falco falcosecurity/falco --namespace falco --create-namespace

# Verify
kubectl get pods -n falco
```

#### Basic Rules

```yaml
# /etc/falco/rules.d/custom.yaml (with Helm: the customRules value)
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

#### Custom Rules

```yaml
- rule: Suspicious file access
  desc: Access to sensitive files
  condition: open_read and (fd.name pmatch (/etc/shadow, /etc/passwd))
  output: Suspicious file access (file=%fd.name user=%user.name command=%proc.cmdline)
  priority: CRITICAL
```

#### Integration with Alertmanager

Falco has no native Alertmanager output: use [Falcosidekick](https://github.com/falcosecurity/falcosidekick), which ships as a dependency of the chart.

```bash
helm upgrade falco falcosecurity/falco --namespace falco --reuse-values \
  --set falcosidekick.enabled=true \
  --set falcosidekick.config.alertmanager.hostport=http://alertmanager:9093
```

## Wazuh

Open-source platform for XDR (Extended Detection and Response), including SIEM, EDR and vulnerability management.

#### Components

- **Manager:** Central server.
- **Agents:** Installed on endpoints.
- **API:** For integration.

#### Installation

```bash
# Automatic script
# 4.14 branch. Wazuh 5.0 changes the rule format and configuration
curl -sO https://packages.wazuh.com/4.14/wazuh-install.sh
bash wazuh-install.sh -a

# Access the web interface
# https://wazuh-server (user: admin, password: generated)
```

#### Agent Configuration

```bash
# On the server to monitor
# First add the Wazuh repository: https://documentation.wazuh.com/4.14/installation-guide/wazuh-agent/wazuh-agent-package-linux.html
WAZUH_MANAGER="wazuh-server-ip" apt install wazuh-agent
systemctl enable wazuh-agent
systemctl start wazuh-agent

# Register the agent
/var/ossec/bin/agent-auth -m wazuh-server-ip
systemctl restart wazuh-agent
```

#### Rules and Alerts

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

The Wazuh dashboard ships panels to visualize:
- Security alerts
- Agent status
- Vulnerabilities
- File integrity

## Integration with the Monitoring Stack

### Prometheus + Grafana

```yaml
# Falco metrics: helm upgrade ... --set metrics.enabled=true
scrape_configs:
  - job_name: 'falco'
    static_configs:
      - targets: ['falco-metrics.falco.svc:8765']
```

### Alerts in Slack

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

## Best Practices

- **Specific Rules:** Customize rules for the environment and avoid false positives.
- **Segmentation:** Monitor different zones (DMZ, internal, cloud).
- **Correlation:** Use the SIEM to correlate events.
- **Response:** Define playbooks for critical alerts.
- **Maintenance:** Update signatures and rules regularly.

## Detection Examples

### Falco: Crypto Mining Detection

```yaml
- rule: Crypto mining detection
  desc: Detect crypto mining activity
  condition: (spawned_process and (proc.cmdline contains "xmrig" or proc.cmdline contains "minerd"))
  output: Crypto mining process detected (command=%proc.cmdline user=%user.name)
  priority: CRITICAL
```

### Wazuh: Rootkit Detection

Wazuh ships its own rootkit detection module ([rootcheck](https://documentation.wazuh.com/4.14/user-manual/capabilities/malware-detection/index.html)) with its rules; there is no need to write one.

## Troubleshooting

```bash
# View Falco logs
kubectl logs -n falco daemonset/falco -c falco

# Check Wazuh agent status
/var/ossec/bin/agent_control -l

# View alerts in real time
tail -f /var/ossec/logs/alerts/alerts.log
```

## References

- [Falco Documentation](https://falco.org/docs/)
- [Falco: Runtime Detection](falco.md)
- [Wazuh Documentation](https://documentation.wazuh.com/)
- [CNCF Falco](https://github.com/falcosecurity/falco)
- [Observability: Centralized Logging with Wazuh](../monitoring/wazuh_logs.md)
- [Incident Response: a practical playbook with TheHive and MISP](respuesta_incidentes.md)
- [Complete Observability Stack](../monitoring/observability_stack.md)
- [Digital forensics on Linux: evidence, memory and timeline](forense_digital.md)
