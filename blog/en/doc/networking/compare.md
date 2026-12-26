---
title: "Let only administrators in over SSH, in Tailscale, NetBird and ZeroTier"
description: "The same rule written for the three mesh networks. You see right away which one you would find easiest to maintain."
updated: 2026-12-26
---

You set up the network, enrol servers and laptops and everything sees everything. It works so well that it stays that way, until you realise that anybody's laptop can open a session against the database.

The rule almost everyone wants first is simple: administrators get into the servers over SSH and nobody else does. Writing it in all three networks shows how they differ better than a feature table.

## Tailscale: a file

The rules live in a text document, the tailnet policy, which you edit in the panel and can keep in Git. The current syntax is [*grants*](https://tailscale.com/docs/features/access-control/grants):

```json
{
  "groups": {
    "group:admins": ["ana@example.com"]
  },
  "tagOwners": {
    "tag:server": ["group:admins"]
  },
  "grants": [
    {"src": ["group:admins"], "dst": ["tag:server"], "ip": ["tcp:22"]}
  ],
  "tests": [
    {"src": "ana@example.com", "accept": ["tag:server:22"]},
    {"src": "luis@example.com", "deny": ["tag:server:22"]}
  ]
}
```

Servers are identified by a tag, set when you enrol them: `sudo tailscale up --advertise-tags=tag:server`. Tagged machines stop belonging to a person.

Anything not allowed is denied, so replacing the initial policy, which allows everything, cuts whatever else you were using. The `tests` block is what I like most: if a future change opens access to someone who shouldn't have it, the console refuses to save it.

## NetBird: groups and policies in the panel

There is no file to edit here. You create the `admins` and `servers` groups, put their machines or users in each, and add a [policy](https://docs.netbird.io/manage/access-control) with these values: source `admins`, destination `servers`, protocol TCP, port 22, one direction only.

That leaves the step people forget. NetBird ships a `Default` policy that connects everything to everything, and your new rule restricts nothing while it is still there. Delete it once you have checked that yours cover what you need.

It is understood at a glance and can be run by someone who doesn't want to learn a syntax. In exchange, to review who changed what you depend on the panel instead of a `git diff`.

## ZeroTier: filtering packets

ZeroTier emulates an Ethernet network and its [*flow rules*](https://docs.zerotier.com/rules/) act as a stateless firewall on packets. You don't think about who starts a connection, but about which packets get through:

```text
drop
  not ethertype ipv4
  and not ethertype arp
  and not ethertype ipv6
;
tag role
  id 1000
  enum 0 none
  enum 1 admin
  default none
;
accept
  ipprotocol tcp
  and dport 22
  and tseq role 1
;
break
  chr tcp_syn
  and not chr tcp_ack
;
accept;
```

The `role` tag is assigned to each member in the panel. The first accepting rule lets port 22 through if the sender is an administrator. The next one cuts any other attempt to open a TCP connection, and the final `accept` lets the rest flow: replies, ping and **all UDP**. If you need to close UDP, you have to write it.

It is the option that gives the most control over traffic and the easiest one to get wrong.

## Check it from the side that must not get in

Whatever the tool. From a machine without permission, `nc -vz <server-ip> 22` has to fail; from an administrator's, it has to answer. The first test is the one that matters and the one hardly anyone runs.

And before closing anything, keep a way in that doesn't depend on the mesh, such as your provider's console.

For sharing out SSH between people and servers, I would stay with Tailscale or NetBird: Tailscale if you want the rules as text and with tests, NetBird if you prefer the panel or need the server at home. I would keep ZeroTier's rules for when you already use it because you need layer 2.

The examples were checked against each project's documentation, not tried on a real network.

## Where to go next

- [Who runs the network and under which licence](vpn_overlay_comparison.md)
- [The comparison table of the three](https://docs.frikiteam.es/en/doc/networking/compare/)
- [Enrolling servers in NetBird without a browser](netbird.md)
