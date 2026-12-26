---
title: "Tailscale, NetBird or ZeroTier: choose by who you want in charge of your network"
description: "All three connect machines behind NAT without opening ports. The difference that matters is who governs the network and under which license."
updated: 2026-12-26
---

You have a NAS at home, a VPS at some provider and a laptop that changes Wi-Fi every day. You want them to see each other without opening ports on the router or hand-maintaining a WireGuard configuration for every pair of machines.

Tailscale, NetBird and ZeroTier all solve that. You install an agent, the machine joins your network and gets a stable address. The agent tries a direct connection between both ends and, if NAT will not allow it, sends the traffic through a relay. To get started, any of the three will do. The real decision is a different one: who is in charge of the network.

## The control plane

Every network has a central server that knows which machines belong to it, hands out keys and addresses and decides who may talk to whom. Traffic is encrypted end to end and normally does not go through it, but whoever controls that server controls who gets in.

With Tailscale that server is theirs, in the cloud. It is the option with the least work: you sign in with your identity provider and that is it. The [Personal plan is free for up to 6 users](https://tailscale.com/pricing). If you do not want to depend on their service there is [Headscale](https://github.com/juanfont/headscale), an unofficial open-source implementation designed for a single network, for personal use or small organisations.

NetBird has its own cloud too, but self-hosting it is a first-class path. The client is BSD-3 and the server components are [AGPLv3](https://github.com/netbirdio/netbird/blob/main/LICENSE). You need a machine with a public domain, TCP 443 and UDP 3478 open, and Docker Compose.

ZeroTier is different underneath: instead of an IP network on top of WireGuard, it emulates an Ethernet switch with its own protocol. That helps if something needs to be on the same layer 2. When self-hosting there is a catch worth knowing beforehand: since version 1.16, the controller has a [source-available license](https://github.com/zerotier/ZeroTierOne/blob/dev/nonfree/LICENSE.md) that allows personal and educational use but requires a paid license for companies, government bodies and non-profits.

## What I would choose

For your own machines, a family or a small group with no wish to maintain anything, Tailscale. If the condition is that the control plane must be yours, especially in a company, NetBird. I would keep ZeroTier for when you need real Ethernet, for instance an old protocol that announces itself by broadcast, and the license works for you.

What I would not use to decide are the speed tables that go around. Performance depends on your CPU, your link and above all on whether the connection is direct or relayed, so the only useful number is the one you measure between your two machines.

## Try it in ten minutes

With Tailscale, on each Linux machine:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
tailscale ping name-of-the-other-machine
```

The last command tells you whether the connection is direct or goes through a relay. If it is relayed and speed matters to you, `tailscale netcheck` shows what your network is allowing.

NetBird is not much different:

```bash
curl -fsSL https://pkgs.netbird.io/install.sh | sh
sudo netbird up
netbird status --detail
```

On a server without a browser, use a setup key with `--setup-key`. If it is self-hosted, also point to your server with `--management-url`. Deploying the server is covered in the [NetBird quickstart](https://docs.netbird.io/selfhosted/selfhosted-quickstart).

## Before you add servers

Change the default policy. A freshly created Tailscale network [lets every device talk to every other](https://tailscale.com/docs/features/access-control/acls), and NetBird creates a [`Default` policy that does the same](https://docs.netbird.io/manage/access-control). It is handy for the first test and a bad idea as soon as someone's laptop and the database share the network.

Define groups (or tags) for servers and people, write down what may reach what and on which ports, and then delete the rule that allows everything. Check from a machine that should not have access that it indeed does not.

## To go further

The technical comparison, with architecture and diagnostic commands, is in the [full documentation page](https://docs.frikiteam.es/en/doc/networking/vpn_overlay_comparison/). If you go with ZeroTier, there is the [installation and basic setup](zerotier.md).

The commands come from the documentation of each project.
