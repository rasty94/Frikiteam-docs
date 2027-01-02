---
title: "Falco: Runtime Detection"
description: "Falco on Debian/Ubuntu hosts and Kubernetes: what it sees and what it does not, installation, custom rules, noise tuning, alert delivery with Falcosidekick and common failures."
keywords: "falco, runtime security, ebpf, modern_ebpf, syscalls, falcosidekick, helm, kubernetes, falco rules"
tags: ['cybersecurity', 'monitoring', 'linux', 'kubernetes', 'ebpf']
updated: 2027-01-02
difficulty: intermediate
estimated_time: 19 min
category: Cybersecurity
status: published
last_reviewed: 2026-12-27
prerequisites:
  - "Linux x86_64 or aarch64 with kernel 5.8 or later and BTF"
  - "systemd and journalctl"
  - "For the Kubernetes part: kubectl and Helm"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Falco: Runtime Detection

## The problem

The image scanner said everything was fine, the firewall only lets through what you expect and the metrics are green. None of that tells you that a process has just read `/etc/shadow`, or that someone has opened a shell in a container that should never have one.

[Falco](https://falco.org/docs/) fills that gap: it watches what processes ask of the kernel, compares it against rules and raises an alert. **It detects, it does not block.**

!!! note "What this covers and what it does not"
    This is Falco in detail: installation, rules, noise, alert delivery and troubleshooting. How it fits with a SIEM is in [Security Monitoring](monitoreo_seguridad.md), and what to do when something fires is in [Incident Response](respuesta_incidentes.md).

## 📋 Table of Contents

- [What it sees and what it does not](#what-it-sees-and-what-it-does-not)
- [Installing on Debian and Ubuntu](#installing-on-debian-and-ubuntu)
- [Installing on Kubernetes](#installing-on-kubernetes)
- [A custom rule](#a-custom-rule)
- [Tuning the noise](#tuning-the-noise)
- [Getting alerts out](#getting-alerts-out)
- [Checking that it works](#checking-that-it-works)
- [Troubleshooting](#troubleshooting)
- [When it is not worth it](#when-it-is-not-worth-it)
- [Best practices](#best-practices)
- [References](#references)

## What it sees and what it does not

The main source is **system calls** (syscalls): running a program, opening a file, connecting a socket. To capture them Falco uses a *driver* in the kernel. The default is [`modern_ebpf`](https://falco.org/docs/concepts/event-sources/kernel/), which ships inside the binary and needs no compiling; it requires a kernel with BPF *ring buffer* and BTF, which is normally true from 5.8 onwards. The alternative is the kernel module (`kmod`).

```mermaid
flowchart LR
    A[Process or container] -->|syscall| B[Kernel]
    B -->|modern_ebpf| C[Falco]
    D[YAML rules] --> C
    C --> E[stdout / syslog]
    C -->|http_output| F[Falcosidekick]
    F --> G[Chat, Alertmanager, etc.]
```

With a single agent per machine you see the processes of the host and of all its containers, because they share the kernel. Some things stay out of reach:

| Do not expect Falco to... | Use instead |
|---|---|
| Prevent the action | SELinux, AppArmor, seccomp, admission policies |
| Find CVEs in images or packages | [Vulnerability scanning](escaneo_vulnerabilidades.md) |
| Understand a SQL injection or the contents of a TLS request | Application logs, WAF |
| See the Kubernetes API with syscalls alone | The [`k8saudit`](https://falco.org/docs/concepts/plugins/) plugin, which reads audit events |
| Survive someone who is already root on the host | Send alerts off the machine immediately |

## Installing on Debian and Ubuntu

With the [official repository](https://falco.org/docs/setup/packages/):

```bash
curl -fsSL https://falco.org/repo/falcosecurity-packages.asc | \
  sudo gpg --dearmor -o /usr/share/keyrings/falco-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/falco-archive-keyring.gpg] https://download.falco.org/packages/deb stable main" | \
  sudo tee /etc/apt/sources.list.d/falcosecurity.list
sudo apt-get update
sudo FALCO_FRONTEND=noninteractive FALCO_DRIVER_CHOICE=modern_ebpf apt-get install -y falco
systemctl status falco-modern-bpf.service
```

The variables skip the wizard and pin the driver. With `modern_ebpf` you need neither `dkms` nor the kernel headers.

The package also ships `falcoctl-artifact-follow.service`, which updates the factory rules on its own. If you would rather change them only when you decide, install with `FALCOCTL_ENABLED=no`.

By default Falco writes to standard output and syslog, so on a host you read alerts with `journalctl`:

```bash
sudo journalctl -u falco-modern-bpf.service -f
```

## Installing on Kubernetes

The [official chart](https://github.com/falcosecurity/charts/tree/master/charts/falco) deploys a DaemonSet, one pod per node. Keep the configuration in a file so you do not depend on a chain of `--set`:

```yaml
# falco-values.yaml
driver:
  kind: modern_ebpf
tty: true          # flushes alerts to the log as soon as they are emitted
```

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm upgrade --install falco falcosecurity/falco \
  --namespace falco --create-namespace \
  --version 9.2.2 -f falco-values.yaml
kubectl -n falco rollout status daemonset/falco
```

Chart version 9.2.2 installs Falco 0.45.2. Check the [releases](https://github.com/falcosecurity/charts/releases) before copying the number.

!!! warning "Pod Security Admission"
    The Falco pod needs privileges on the node. If your cluster applies the `baseline` or `restricted` levels by default, label the namespace with `pod-security.kubernetes.io/enforce=privileged` or the DaemonSet will not create pods.

## A custom rule

A [rule](https://falco.org/docs/concepts/rules/) has a condition, a message and a priority. It relies on **macros** (named pieces of condition) and **lists**. The factory ones are in [`falco_rules.yaml`](https://github.com/falcosecurity/rules/blob/main/rules/falco_rules.yaml); yours go elsewhere.

This example alerts when a container process opens something under `/etc` for writing:

```yaml
# /etc/falco/rules.d/propias.yaml
- rule: Write below etc in container
  desc: A container process opened a file under /etc for writing
  condition: >
    open_write
    and container
    and fd.name startswith /etc/
  exceptions:
    - name: expected_writer
      fields: [container.image.repository, proc.name]
  output: >
    Write below /etc in a container | file=%fd.name process=%proc.name
    command=%proc.cmdline image=%container.image.repository
    k8s_ns=%k8s.ns.name k8s_pod=%k8s.pod.name
  priority: WARNING
  tags: [container, filesystem, local]
```

`open_write` and `container` are macros from the factory rules. That is why validation has to load both files, in this order:

```bash
sudo falco -V /etc/falco/falco_rules.yaml -V /etc/falco/rules.d/propias.yaml
```

With the default configuration Falco watches those files and reloads the rules on save. On Kubernetes, the same rule goes into the `customRules` value, which the chart mounts in `/etc/falco/rules.d`:

```yaml
# added to falco-values.yaml
customRules:
  propias.yaml: |-
    - rule: Write below etc in container
      desc: A container process opened a file under /etc for writing
      condition: open_write and container and fd.name startswith /etc/
      exceptions:
        - name: expected_writer
          fields: [container.image.repository, proc.name]
      output: Write below /etc in a container | file=%fd.name process=%proc.name image=%container.image.repository
      priority: WARNING
      tags: [container, filesystem, local]
```

!!! warning "The first matching rule wins"
    The default is [`rule_matching: first`](https://github.com/falcosecurity/falco/blob/master/falco.yaml): for a given event only the first matching rule fires, in load order. The factory rules are loaded first, so they can shadow yours. `rule_matching: all` evaluates all of them, at a higher cost.

## Tuning the noise

Do not edit `falco_rules.yaml`: an update replaces it. Everything is changed from your own files with [`override`](https://falco.org/docs/concepts/rules/overriding/). From finest to coarsest:

**1. Add an exception** to a rule, for one specific image and process:

```yaml
- rule: Write below etc in container
  exceptions:
    - name: expected_writer
      values:
        - [docker.io/library/nginx, sed]
  override:
    exceptions: append
```

**2. Redefine a macro** meant for that. Many factory rules include empty `user_*` macros you can fill in:

```yaml
- macro: user_expected_terminal_shell_in_container_conditions
  condition: (container.image.repository = docker.io/library/nginx)
  override:
    condition: replace
```

**3. Disable the rule**, only if it is of no use to you in any case:

```yaml
- rule: Terminal shell in container
  enabled: false
  override:
    enabled: replace
```

These blocks go in a file loaded after the definition they modify, or further down in the same file. [Exceptions](https://falco.org/docs/concepts/rules/exceptions/) are preferable to chaining `and not ...` in the condition.

In addition, `priority` in `falco.yaml` (default `debug`) discards rules below the level you set, and each Falcosidekick output accepts its own minimum priority.

## Getting alerts out

An alert that stays in one server's journal is read by nobody. [Falcosidekick](https://github.com/falcosecurity/falcosidekick) receives events over HTTP and distributes them to chat, Alertmanager, log stores and other destinations. The example uses Telegram.

### On a host

Keep the secrets in `/etc/falcosidekick.env`, readable only by root (`chmod 600`):

```ini
TELEGRAM_TOKEN=<bot-token>
TELEGRAM_CHATID=<chat-id>
TELEGRAM_MINIMUMPRIORITY=warning
```

```bash
sudo docker run -d --name falcosidekick --restart unless-stopped \
  -p 127.0.0.1:2801:2801 --env-file /etc/falcosidekick.env \
  falcosecurity/falcosidekick:2.35.1
```

And tell Falco to send JSON to that port:

```yaml
# /etc/falco/config.d/outputs.yaml
json_output: true
http_output:
  enabled: true
  url: http://127.0.0.1:2801/
```

```bash
sudo systemctl restart falco-modern-bpf.service
curl -X POST http://127.0.0.1:2801/test
```

The `/test` endpoint sends a test event to the configured outputs. With a high minimum priority it may get filtered: lower the threshold while testing.

### On Kubernetes

Falcosidekick is a dependency of the Falco chart and, when you enable it, the chart itself configures `json_output` and `http_output`. Secrets go in a Secret, not in `values.yaml`:

```bash
kubectl -n falco create secret generic falcosidekick-telegram \
  --from-env-file=falcosidekick.env
```

```yaml
# added to falco-values.yaml
falcosidekick:
  enabled: true
  config:
    existingSecret: falcosidekick-telegram
```

Run the earlier `helm upgrade --install` again. Falco 0.45.2 goes with Falcosidekick chart 0.14 (version 2.35.1); the 3.x line, in beta, changes the configuration format, so do not mix examples.

## Checking that it works

A detection tool you have never seen fire is an assumption. On the host:

```bash
sudo cat /etc/shadow > /dev/null
sudo journalctl -u falco-modern-bpf.service --since "2 minutes ago" | grep -i sensitive
```

The factory rule `Read sensitive file untrusted` should appear. For the custom rule, with Docker:

```bash
docker run --rm alpine sh -c 'echo test >> /etc/motd'
```

On Kubernetes:

```bash
kubectl run falco-test --image=nginx
kubectl wait --for=condition=Ready pod/falco-test
kubectl exec falco-test -- sh -c 'echo test >> /etc/motd'
kubectl logs -n falco -l app.kubernetes.io/name=falco -c falco --since=2m --tail=-1 | grep "below /etc"
kubectl delete pod falco-test
```

To test many rules at once there is [`event-generator`](https://falco.org/docs/concepts/event-sources/kernel/sample-events/). Some actions modify files, so run it inside a container and never in production.

## Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| The service or pod does not start | Kernel without BTF or too old, or insufficient permissions | Check the log, `uname -r` and that `/sys/kernel/btf/vmlinux` exists. See [start-up errors](https://falco.org/docs/troubleshooting/start-up-error/) |
| Error when loading rules | Unknown macro or field, file order or indentation | `falco -V` with the files in load order |
| Your rule does not fire | An earlier rule matches the same event, or `priority` discards it | Review `rule_matching` and the priority threshold |
| Fields showing `<NA>` | Container metadata not yet available or not applicable | See [missing fields](https://falco.org/docs/troubleshooting/missing-fields/) |
| Dropped events warning | Falco does not consume as fast as syscalls arrive | Raise `engine.modern_ebpf.buf_size_preset` and simplify rules. See [dropped events](https://falco.org/docs/troubleshooting/dropping/) |
| `kubectl logs` lags behind | Buffered output | `tty: true` in the chart |
| Nothing reaches Telegram | `json_output` missing, wrong URL or high minimum priority | `POST /test` and Falcosidekick logs |

## When it is not worth it

- **Nobody is going to look at the alerts.** Without a recipient or an agreed first step, you only pile up records.
- **You do not control the kernel.** In environments without your own nodes or without privileged DaemonSets, such as [AWS Fargate](https://docs.aws.amazon.com/eks/latest/userguide/fargate.html), you cannot deploy it this way.
- **The basics are still pending.** Patches, firewall, SSH without passwords and [hardening](hardening_linux.md) reduce more risk than detecting late.
- **You want inventory, file integrity or log correlation.** That is SIEM territory, such as [Wazuh](../monitoring/wazuh_logs.md).

It does pay off with containers from third-party images, shared clusters or exposed servers where an unexpected shell is a clear signal.

## Best practices

- Keep custom rules and `falco-values.yaml` in Git, without secrets, and validate with `falco -V` before deploying.
- Start by sending only `warning` or higher and widen when the volume is manageable.
- Keep each exception as narrow as possible, with a reason written next to it.
- Watch Falco too: if the service stops, you want to know.
- Repeat the `/etc/shadow` test after every update.

## References

- [Falco documentation](https://falco.org/docs/)
- [Host installation](https://falco.org/docs/setup/packages/) and [on Kubernetes](https://falco.org/docs/setup/kubernetes/)
- [Driver and kernel requirements](https://falco.org/docs/concepts/event-sources/kernel/)
- [Rule overrides](https://falco.org/docs/concepts/rules/overriding/) and [exceptions](https://falco.org/docs/concepts/rules/exceptions/)
- [Official rules](https://github.com/falcosecurity/rules)
- [Official charts](https://github.com/falcosecurity/charts)
- [Falcosidekick 2.35.1](https://github.com/falcosecurity/falcosidekick/tree/2.35.1)
