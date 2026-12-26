---
title: "Find out when someone opens a shell inside a container"
description: "Falco on Kubernetes in three steps: install it, trigger an alert on purpose and make it reach you somewhere you will see it."
updated: 2026-12-26
---

Your metrics say the service is responding and the logs have no errors. Meanwhile, someone could be inside a container reading environment variables, and none of that would show up, because the application does not know it is happening.

To see it you have to watch what processes ask the kernel for. That is what [Falco](https://falco.org/docs/) does: it observes system calls on each node, compares them against a set of rules and warns you. It warns, it does not block. Better to be clear about that from the start.

## Installing it

You need a cluster with Linux nodes running a reasonably recent kernel, and Helm:

```bash
helm repo add falcosecurity https://falcosecurity.github.io/charts
helm repo update
helm install falco falcosecurity/falco \
  --namespace falco --create-namespace \
  --set tty=true

kubectl get pods -n falco
```

It is deployed as a DaemonSet, so you will see one pod per node. `tty=true` makes alerts show up in the logs immediately, without waiting for a buffer to fill.

## Triggering an alert

A detection tool you have never seen fire is an assumption. So make it fire. Create a test deployment and get into it:

```bash
kubectl create deployment nginx --image=nginx
kubectl exec -it deploy/nginx -- sh
```

Type `exit` and look at what Falco recorded:

```bash
kubectl logs -n falco -l app.kubernetes.io/name=falco -c falco | grep -i shell
```

You should find an alert from the `Terminal shell in container` rule, which is among [the stock rules](https://github.com/falcosecurity/rules/blob/main/rules/falco_rules.yaml), with the pod, the user and the command. You did not have to write anything.

## Getting it to you

Nobody reads an alert sitting in a pod log. Falcosidekick collects Falco events and forwards them, and it ships as a dependency of the same chart. For Slack:

```bash
helm upgrade falco falcosecurity/falco --namespace falco --reuse-values \
  --set falcosidekick.enabled=true \
  --set falcosidekick.config.slack.webhookurl="$SLACK_WEBHOOK"
```

The webhook is a secret: whoever has it can write to your channel. Put it in a variable and do not push it to Git inside a `values.yaml`.

Repeat the `kubectl exec` and check that the message arrives. If you use Alertmanager, the same Falcosidekick knows how to talk to it.

## The noise

This is where these things get abandoned. You install it, warnings come in about tasks that are normal in your environment (a job that opens a shell, an agent that reads sensitive files), you mute the channel and a week later nobody looks.

Spend the first few days reading what fires. Whenever something is legitimate, add a narrow exception, for that container and that process, in your own rules (`customRules` in the chart). Do not edit the original rules file, because it gets replaced on upgrade. And do not disable a whole rule for a single case.

When something does fire for real, you should already know who looks at it and what they do first. Without that you have a very detailed record of what you did not attend to.

## And the servers that are not Kubernetes

For ordinary machines the usual tool is Wazuh: an agent on each host and a central server that correlates logins, file changes and vulnerabilities. If you are going to install it, bear in mind that [Wazuh 5.0 changes the format of rules and configuration](https://documentation.wazuh.com/current/migration-guide/index.html) compared with the 4.x branch, so many tutorials you find will not work as they are.

The steps are checked against the official chart and rules, but untested on a cluster.

## Where to go next

For when something fires for real, keep the [incident response playbook](respuesta_incidentes.md) at hand. Custom rules, Prometheus metrics and Wazuh step by step are on the [security monitoring page of the documentation](https://docs.frikiteam.es/en/doc/cybersecurity/monitoreo_seguridad/).
