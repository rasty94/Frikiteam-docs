---
title: "Watch a Linux server with Falco without ending up muting it"
description: "Install Falco on Debian or Ubuntu, check that it fires, write your own rule and cut the noise without touching the factory rules."
updated: 2026-12-27
---

You have a server running a handful of containers. The firewall is in place, updates are current and the metrics are green. If tomorrow a process reads `/etc/shadow` or someone changes the configuration inside a container, how would you find out?

[Falco](https://falco.org/docs/) answers that by watching system calls, that is, what each process asks of the kernel, and comparing them against rules. It sees the host and its containers because they share a kernel. It does not block anything or look for vulnerabilities: it tells you something is happening.

## Install it and watch it fire

You need a kernel with BTF, normally 5.8 or later, to use the [`modern_ebpf`](https://falco.org/docs/concepts/event-sources/kernel/) driver, which is built in and needs no compiling. On Debian or Ubuntu, with the [official repository](https://falco.org/docs/setup/packages/):

```bash
curl -fsSL https://falco.org/repo/falcosecurity-packages.asc | \
  sudo gpg --dearmor -o /usr/share/keyrings/falco-archive-keyring.gpg
echo "deb [signed-by=/usr/share/keyrings/falco-archive-keyring.gpg] https://download.falco.org/packages/deb stable main" | \
  sudo tee /etc/apt/sources.list.d/falcosecurity.list
sudo apt-get update
sudo FALCO_FRONTEND=noninteractive FALCO_DRIVER_CHOICE=modern_ebpf apt-get install -y falco
```

Before writing anything, trigger an alert:

```bash
sudo cat /etc/shadow > /dev/null
sudo journalctl -u falco-modern-bpf.service --since "2 minutes ago" | grep -i sensitive
```

You should see the `Read sensitive file untrusted` rule, one of those that ship by default. If it does not show up, stop there: first check that the service is running.

## Your first rule

It gets interesting when you tell it what is unusual on your machine. A good candidate is something inside a container writing to `/etc`. Save this to `/etc/falco/rules.d/propias.yaml`:

```yaml
- rule: Write below etc in container
  desc: A container process opened a file under /etc for writing
  condition: open_write and container and fd.name startswith /etc/
  exceptions:
    - name: expected_writer
      fields: [container.image.repository, proc.name]
  output: Write below /etc in a container | file=%fd.name process=%proc.name image=%container.image.repository
  priority: WARNING
```

`open_write` and `container` are macros defined in the factory rules, so validation has to load both files:

```bash
sudo falco -V /etc/falco/falco_rules.yaml -V /etc/falco/rules.d/propias.yaml
```

To try it, `docker run --rm alpine sh -c 'echo test >> /etc/motd'`. Keep in mind that by default Falco stops at the first rule that matches an event, and the factory rules load before yours.

## The noise

This is where the tool either survives or does not. Some container will write to `/etc` on startup because that is how the image is built, and if every restart sends you a message you will end up muting the channel.

The temptation is to edit `falco_rules.yaml` or switch the rule off. The first is lost at the next update; the second leaves you blind to the case that mattered. In your own file, below the rule, add an exception for that image and that process:

```yaml
- rule: Write below etc in container
  exceptions:
    - name: expected_writer
      values:
        - [docker.io/library/nginx, sed]
  override:
    exceptions: append
```

The same [`override`](https://falco.org/docs/concepts/rules/overriding/) mechanism works on the default rules without touching their file. I would spend a few days reading what fires before connecting any notification, and only send out `warning` or higher.

## Get it off the server

A warning in the journal is read by nobody, and whoever gets root can delete it. [Falcosidekick](https://github.com/falcosecurity/falcosidekick) receives Falco events over HTTP and forwards them to Telegram, Slack, Alertmanager and other destinations. You run it as a container and enable `json_output` and `http_output` in Falco; the full configuration is in the documentation.

There are cases where I would not install it. If nobody is going to look at the alerts, or you do not know what you would do on receiving one, it is work with no return. If you still have password SSH or unpatched packages, start there. And if what you want is to correlate logins and file changes across many machines, look at a SIEM first.

## Keep reading

The [full Falco page](https://docs.frikiteam.es/en/doc/cybersecurity/falco/) covers the Kubernetes deployment, Telegram step by step and the usual failures. If yours is a cluster, start with [detecting a shell inside a container](monitoreo_seguridad.md).
