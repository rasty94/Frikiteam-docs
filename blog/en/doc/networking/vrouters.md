---
title: "OPNsense, pfSense, CHR or VyOS: choosing a virtual router without overthinking it"
description: "Four virtual routers, one question that rules out two of them and a simple throughput test to decide between whatever is left."
updated: 2026-12-26
---

You have a hypervisor, two networks to separate and a free afternoon to set up the router. You search for which one to use and come away with four names, twenty comparison tables and the same doubt you started with.

Most of those tables are unnecessary. All four do NAT, firewalling, VPN and dynamic routing. What really differs is how you will work with it every day. I have used three of them: OPNsense, VyOS and MikroTik.

## The question that rules out half

Do you want a web interface, or do you want the configuration to be text?

If you want a web UI, with rule lists and buttons, you are choosing between OPNsense and pfSense. Both are based on FreeBSD and use `pf`, so they look a lot alike. If you would rather type commands, keep the configuration in Git and apply it with a script, look at VyOS, which is Linux with FRR for routing and a declarative CLI.

MikroTik CHR sits in between. It is RouterOS in a virtual machine, with an interface (WinBox and WebFig) and a very complete CLI.

## OPNsense or pfSense

For a home lab or a small office I would start with OPNsense: the interface is more modern, it has a good plugin catalogue and it is updated often. pfSense has the years on its side, with a huge community and plenty of older documentation, which you appreciate when something breaks at an odd hour. If you would rather have a physical box than a virtual machine, I think a MikroTik hAP ac is a good option too.

With pfSense, check which edition you are downloading. There is a community one (CE) and a commercial one (Plus), with [different release schedules](https://docs.netgate.com/pfsense/en/latest/releases/versions.html), and not everything you read applies to both.

If you already know one of the two, stick with it. Migrating just to try rarely pays off.

## The CHR catch

CHR makes sense if you already work with MikroTik gear or if your thing is heavy routing, the kind a small provider does. Before you deploy it, look at the licence.

Freshly installed it runs at the free level, with no expiry, but each interface [sends at most 1 Mbit/s](https://manual.mikrotik.com/docs/getting-started/routeros-licensing/chr/chr-licensing/). That is plenty for learning RouterOS. It is not enough for your home to go out through it. The paid levels are perpetual (1 Gbit/s, 10 Gbit/s or unlimited) and can be trialled for 60 days.

## When VyOS

When you want to know what changed last Tuesday. In VyOS the whole configuration can be dumped as a list of commands, put in a repository and each change reviewed before it is applied. With several routers, or with BGP involved, that matters more than any dashboard.

In exchange, nothing holds your hand. And the syntax has changed between versions, so an example found somewhere may not work on yours. For a first router at home I would not start here, unless learning that way of working is exactly what you want.

## If you are torn between two

Install both on the same hypervisor, with the same interfaces and the same resources, and measure. With `iperf3` from one network to the other, through the router, you have the basics:

```bash
# On a machine in network B
iperf3 -s

# On a machine in network A
iperf3 -c 192.168.20.10 -t 30 -P 4
```

Replace the IP with your server's. Repeat with the VPN up, which is where the CPU tends to suffer, and do three runs of each before believing a number. Then cause a failure: shut down an interface, restore a configuration backup on a clean machine. The router you know how to recover is the one that suits you.

## Before you expose it

Whichever it is, change the default credentials, leave administration reachable only from the management network, block inbound WAN traffic by default and keep a copy of the configuration off the machine. And try restoring it once, while nothing is urgent yet.

## Where to go next

If the configuration-as-text idea appeals to you, continue with [the VyOS guide](vrouter_vyos.md). To measure properly there is a [benchmark template](vrouter_benchmark_template.md), and the full table with criteria and targets is on the [vRouters page of the documentation](https://docs.frikiteam.es/en/doc/networking/vrouters/).
