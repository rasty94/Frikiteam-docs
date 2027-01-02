---
title: "VyOS without locking yourself out: changing a router over SSH with a safety net"
description: "How a change is applied in VyOS, why commit and save are different things and how to touch the firewall without losing access."
updated: 2026-12-26
---

You are connected to the router over SSH, you change a firewall rule, press Enter and the terminal freezes. You have just sawn off the branch you were sitting on.

VyOS has a net for that, and along with it a way of working that is worth it: the configuration is a text tree that you edit, review and only then apply. Let us build a minimal router with it.

## Two modes and three steps

When you log in you are in operational mode, where you can look but not change anything. With `configure` you start editing a copy of the configuration:

```bash
configure
set system host-name vyos-lab
compare
commit
save
exit
```

`set` and `delete` only touch the copy. `compare` shows you what is going to change. `commit` validates it and applies it to the running router, and `save` writes it for the next boot. If you skip `save`, everything works perfectly until the machine reboots.

## A router that reaches the Internet

With `eth0` facing out and `eth1` facing your network:

```bash
configure
set interfaces ethernet eth0 address 'dhcp'
set interfaces ethernet eth1 address '192.168.10.1/24'
set interfaces ethernet eth1 description 'LAN'
set system name-server '1.1.1.1'

set nat source rule 100 outbound-interface name 'eth0'
set nat source rule 100 source address '192.168.10.0/24'
set nat source rule 100 translation address 'masquerade'

set service ssh port '22'
commit
save
```

The SSH line is needed because the service is not enabled in the default configuration. Also change the password of the `vyos` user, and move to a public key as soon as you can.

This is the syntax of VyOS 1.4 and later. In 1.3 several things were written differently, so check `show version` before pasting anything and use the documentation for that version.

## The firewall, with the parachute on

We want SSH access to the router only from the LAN. First make sure that what already works is saved. Then:

```bash
set firewall global-options state-policy established action 'accept'
set firewall global-options state-policy related action 'accept'
set firewall ipv4 input filter default-action 'drop'
set firewall ipv4 input filter rule 10 action 'accept'
set firewall ipv4 input filter rule 10 inbound-interface name 'eth1'
set firewall ipv4 input filter rule 10 protocol 'tcp'
set firewall ipv4 input filter rule 10 destination port '22'
set firewall ipv4 input filter rule 50 action 'accept'
set firewall ipv4 input filter rule 50 source address 127.0.0.0/8
compare
commit-confirm 5
```

Rule 50 accepts what the router sends to itself. If it also serves DHCP or DNS to the LAN, add a rule for each.

`commit-confirm 5` applies the changes and gives you five minutes. Open a second SSH session from the LAN. If it gets in, go back to the first one and type `confirm`, then `save`.

If it does not get in, do nothing. After five minutes the router [reboots and comes up with the saved configuration](https://docs.vyos.io/en/latest/cli.html). It is a real reboot, with an outage for everyone going through it, so do not try it at midday on a network with people on it. Some versions let you change this so that it reloads without rebooting. And this is why you do not `save` before `confirm`: you would be saving the mistake.

Watch out for `default-action 'drop'`: it also blocks everything else coming to the router from your LAN. If the router hands out DHCP, resolves DNS or you want it to answer ping, each of those needs its own rule. The first two lines of the block let in the replies to what the router itself initiates, such as its DNS queries.

These rules protect the router. Traffic going through it uses the `forward` chain, which we have not touched here.

## Keep it written down elsewhere

The best part of having the configuration as text comes now:

```bash
show configuration commands
```

That gives you the whole router back as a list of `set` commands. Keep it in a private repository (it contains details of your network and may contain secrets) and you will have history, readable diffs and a recipe to rebuild it on a clean machine. The next step, whenever you feel like it, is applying changes from there with the `vyos.vyos` Ansible collection.

Decide one thing from the start: if the repository rules, whatever someone changes by hand is either lost or brought into the repository. Two sources of truth are none.

## Where to go next

If you are going to speak BGP with someone, read [ASN and BGP](asn_bgp.md) first. OSPF, BGP, deployment on Proxmox and a troubleshooting table are on the [VyOS page of the documentation](https://docs.frikiteam.es/en/doc/networking/vrouter_vyos/).
