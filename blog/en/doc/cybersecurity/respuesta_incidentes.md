---
title: "The alert fired: the first hour without destroying the evidence"
description: "What to do, and in what order, when there are signs of an intruder: decide if it is real, capture memory, isolate without powering off and revoke access."
updated: 2026-12-26
---

It is 03:14 and Falco reports that someone has opened a shell inside a production pod. The first impulse is to delete the pod or reboot the machine. That wipes out almost everything that would tell you how they got in. Mine have mostly been servers going down, storage problems and runaway resource usage.

## First, is it real?

Read which rule fired, not just the title. Compare the time with deployments and maintenance windows: sometimes it is a colleague debugging. Look at where the connection comes from and whether it repeats.

If you are torn between two severity levels, take the higher one. Lowering it when you have more data is easy.

And have one person in charge. It does not have to be whoever is typing: they decide, write things down and notify. Open a channel for the incident and write everything there, with the time. If you suspect the attacker can read your chat, use something else.

## Before touching anything, memory

RAM holds things that are not on disk: processes whose executable has already been deleted, open connections, keys in the clear. And it changes every second. On Linux, [AVML](https://github.com/microsoft/avml) dumps it without compiling modules:

```bash
sudo ./avml /evidence/INC-42-mem.lime
sha256sum /evidence/INC-42-mem.lime | tee /evidence/INC-42-mem.sha256
```

Write the dump to an external or remote disk if you can, so you do not overwrite data on the affected one. Then take a disk snapshot, from the cloud or the hypervisor. Note what you collected, who did it, when, and its hash. If this ends up with the insurer or in court, that sheet is what makes the evidence count.

## Isolating is not powering off

Cut the network and leave the machine running. In Kubernetes, remove the label the Service uses from the pod: it stops receiving traffic, the ReplicaSet creates a healthy one and the suspect stays there to be studied.

```bash
kubectl logs payments-7d9f-x2k4 -n prod --timestamps > pod.log
kubectl label pod payments-7d9f-x2k4 -n prod app- quarantine=INC-42 --overwrite
kubectl apply -f quarantine-netpol.yaml
```

```yaml
# quarantine-netpol.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: quarantine
  namespace: prod
spec:
  podSelector:
    matchLabels:
      quarantine: INC-42
  policyTypes: [Ingress, Egress]
```

There are three traps here. Policies [add up](https://kubernetes.io/docs/concepts/services-networking/network-policies/): if another one in the namespace allows traffic to all pods, yours keeps it. Connections that were already open may stay alive, depending on the network plugin. And if the plugin does not enforce NetworkPolicy, the YAML is accepted and does nothing. Check it from a test pod with the same label, against an IP that used to answer.

On the node, `kubectl cordon` so no new workloads arrive. Leave `drain` for later: it moves things, and you may be spreading the problem.

## Revoke in the right order

Live sessions first, secrets next. Changing a password does not throw out someone who is already inside.

In AWS you have to deactivate the key and also deny temporary credentials issued before now. In Kubernetes, a short-lived ServiceAccount token [cannot be revoked on its own](https://kubernetes.io/docs/reference/access-authn-authz/service-accounts-admin/): you delete and recreate the ServiceAccount, after saving its YAML. And rotate everything the compromised credential could read, as well as the credential itself.

If the key leaked into a repository that has ever been public, cleaning the Git history is useless. Revoke it and check the logs to see what it was used for.

## Before the hour is up

Ask yourself whether personal data is affected. The GDPR gives you [72 hours from the moment you know](https://eur-lex.europa.eu/eli/reg/2016/679/oj) to notify the authority, unless a risk to people is unlikely. Do not make that call alone from a console: tell whoever handles legal.

Export the logs that rotate soon, inform management even if it is three lines, and say when the next update will be. If it is going to be long, organize shifts.

Having the service back up does not close the incident. You still need to know how they got in, remove all persistence and rebuild from a clean image. If you restore a backup, make it one from before the intrusion.

None of this gets improvised well at three in the morning. Write down today who is in charge, where evidence is stored and how to isolate a pod, and rehearse it once calmly.

Rehearse the commands in a lab before you need them.

## Keep going

- [The full playbook](https://docs.frikiteam.es/en/doc/cybersecurity/respuesta_incidentes/), with TheHive, MISP, post-mortem and three step-by-step scenarios
- [Linux digital forensics](forense_digital.md)
