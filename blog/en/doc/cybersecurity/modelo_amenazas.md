---
title: "A threat model in one afternoon: deciding what to protect first"
description: "A short method to list what matters, see how someone would get in and order the mitigations, with STRIDE, OWASP Top 10 and MITRE ATT&CK as aids."
updated: 2026-12-26
---

You have turned on the second factor, added an image scanner and hardened SSH. Meanwhile, the database panel is still reachable from outside with the password from day one. Each measure made sense; what was missing was a look at the whole.

A threat model is that look: what you have to protect, what can go wrong and what you fix first. For a small system it fits in an afternoon and a sheet of paper.

## Draw what there is

Sketch the pieces and the paths data takes between them. A hand-drawn diagram will do. What matters are the boundaries, the points where something passes from a zone you trust less to one you trust more: from the internet to the proxy, from the proxy to the application, from the pipeline to the cluster. That last one is often forgotten, and whoever controls your CI can usually deploy whatever they like.

Limit the scope to one service. "The whole infrastructure" never gets finished.

Next to the drawing, write down the assets: customer data, credentials, backups, the running service itself. For each one, think about what would happen if it leaked, were altered or disappeared.

## Ask about every arrow

STRIDE is a list of six questions so you don't depend on imagination. Can someone pose as somebody else (*spoofing*)? Modify data (*tampering*)? Deny having done something because there was no record (*repudiation*)? Read what they shouldn't (*information disclosure*)? Take the service down (*denial of service*)? Gain more permissions (*elevation of privilege*)?

Not all of them apply to everything. Write down only the answers that make you uncomfortable.

If you draw a blank, two catalogues help. The [OWASP Top 10 2025](https://owasp.org/Top10/2025/) gathers the main risks of web applications: broken access control leads, misconfiguration follows and the supply chain gets a category of its own. [MITRE ATT&CK](https://attack.mitre.org/tactics/enterprise/) describes what an attacker does in phases, from reconnaissance to impact, and helps you think about what happens after they get in.

## Order and decide

Give each threat a likelihood and an impact; three levels are plenty. Don't look for precision, look for the order. At the top ends up what is easy to try and hurts a lot.

For each of the first ones, decide: you mitigate it, you remove the piece that causes it, or you accept it and write it down. Removing is usually cheapest. That exposed panel doesn't need a detection system, it needs to stop being exposed.

An example in a cluster: the API server is reachable from the internet; if someone gets a credential, they can launch pods and from there try to escalate. The mitigations follow from the path: a non-public API server, tight RBAC permissions, admission control that rejects privileged pods and audit logs that someone looks at.

The useful result is a short list of tasks with an owner. Go back to it when the architecture changes, which is when the drawing stops being true.

If you prefer a tool to a sheet of paper, [OWASP Threat Dragon](https://owasp.org/www-project-threat-dragon/) guides the drawing and the threats. I would start on paper.

## Where to go next

To check whether the mitigations hold, continue with [basic pentesting on your own infrastructure](pentesting_basico.md). The categories and tactics are listed on the [threat model page](https://docs.frikiteam.es/en/doc/cybersecurity/modelo_amenazas/).
