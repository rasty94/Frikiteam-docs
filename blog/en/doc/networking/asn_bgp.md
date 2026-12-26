---
title: "Your first BGP session without announcing what you shouldn't"
description: "A second provider or MetalLB in BGP mode: which ASN to use, how to filter what you announce and accept, and how to check it before calling the session good."
updated: 2026-12-26
---

One day static routes stop being enough. You sign up a second provider, or you want MetalLB to announce your cluster's IPs to your router, and suddenly you have to speak BGP.

The protocol itself gets going with a few lines. The delicate part is that BGP believes what it's told: if you announce a prefix that isn't yours, or hand one provider the routes you learned from the other, some traffic starts going where it shouldn't. So the configuration worth learning is the one that says what goes out and what comes in.

## Which number to give yourself

Every network taking part is an Autonomous System (AS) with a number, the ASN. For a lab, or to talk between your own devices, use a private one: 64512 to 65534, or 4200000000 to 4294967294 if you'd rather use the 32-bit ones ([RFC 6996](https://www.rfc-editor.org/rfc/rfc6996)). To reach the Internet through two providers with your own address space you need a public ASN, requested through a regional registry (in Europe, RIPE).

A session between different ASNs is called eBGP; inside the same one, iBGP. What follows is eBGP.

## The configuration I'd use

As a Linux example, [FRRouting](https://docs.frrouting.org/en/latest/bgp.html). The addresses are documentation ones; put yours in. It hasn't been tried in a lab: it comes from the FRR documentation.

```text
ip route 198.51.100.0/24 blackhole
!
router bgp 65001
 bgp router-id 192.0.2.10
 neighbor 203.0.113.1 remote-as 65002
 !
 address-family ipv4 unicast
  network 198.51.100.0/24
  neighbor 203.0.113.1 prefix-list MIS-PREFIJOS out
  neighbor 203.0.113.1 prefix-list DEL-OPERADOR in
  neighbor 203.0.113.1 maximum-prefix 10
 exit-address-family
!
ip prefix-list MIS-PREFIJOS seq 5 permit 198.51.100.0/24
ip prefix-list DEL-OPERADOR seq 5 permit 0.0.0.0/0
```

`MIS-PREFIJOS` ("my prefixes") lets your block out and nothing else. `DEL-OPERADOR` ("from the provider") accepts only the default route, which is enough for many small networks and saves you from loading the full Internet table. `maximum-prefix` is the safety net: if the other side one day sends you thousands of routes, the session drops instead of swallowing them.

The first line looks spare and isn't. The `network` statement may require the prefix to exist in the routing table before announcing it ([depending on version and profile](https://docs.frrouting.org/en/latest/bgp.html)), and the `blackhole` route provides that.

FRR's traditional profile also ships with `bgp ebgp-requires-policy`, which follows [RFC 8212](https://www.rfc-editor.org/rfc/rfc8212): on an eBGP session with no inbound filter it accepts nothing, and with no outbound filter it announces nothing. If the session is up with zero routes, look there. Don't turn it off to get unstuck.

If you use BIRD, the equivalent is a specific `export where` in the `ipv4` channel. An `export all` towards a provider is exactly the mistake you're trying to avoid.

## Checking it from your side

An established session tells you nothing about what's going through it. Look at both:

```bash
vtysh -c "show bgp summary"
vtysh -c "show bgp ipv4 unicast neighbors 203.0.113.1 advertised-routes"
```

In the first, a number in the `State/PfxRcd` column means the session is up and counts the prefixes received. A word such as `Active` or `Idle` means it isn't: check there's IP connectivity, that TCP port 179 isn't filtered and that both ASNs match what each side expects.

The second is the one I'd always look at before going home. Your prefix should be there and nothing else.

## What comes next

Filters protect you from your own mistakes and your direct neighbour's. For those of people further away there's RPKI, which lets your router check whether the AS announcing a prefix is authorised to do so ([RFC 6811](https://www.rfc-editor.org/rfc/rfc6811)). If you hold your own block, creating its ROA at your registry comes first; validating what you receive, second.

With two providers, `LOCAL_PREF` also comes into play, to choose your way out, and `AS_PATH` prepending, to suggest the way in. I'd leave that until both sessions work and are filtered.

## Keep going

- [ASN and BGP in the docs](https://docs.frikiteam.es/en/doc/networking/asn_bgp/), with attributes, communities and examples for Cisco, Junos and BIRD
- [vRouters and virtual firewalls](vrouters.md), to build the lab without hardware
