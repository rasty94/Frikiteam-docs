---
title: "Splitting a /24 into networks of different sizes with VLSM"
description: "The order in which to assign subnets, a full example with its ranges and the addresses you can't use even though the maths includes them."
updated: 2026-12-26
---

You are handed the network `192.168.1.0/24` and five groups to fit into it: 50 computers in administration, 25 in sales, 12 in development, 5 servers and a link between two routers. Cut it into equal pieces and it doesn't work. Five pieces force you to make eight of 32 addresses, and the 50 in administration don't fit in 32.

The way out is to give each group a subnet of its own size. That is VLSM, variable length subnet masking.

## Pick the size

A subnet always has a number of addresses that is a power of two, and on an ordinary LAN you lose two of them: the network and the broadcast address. For each group, find the first size its computers fit in.

| Group | Needs | Prefix | Hosts it takes |
|---|---|---|---|
| Administration | 50 | /26 | 62 |
| Sales | 25 | /27 | 30 |
| Development | 12 | /28 | 14 |
| Servers | 5 | /29 | 6 |
| Link | 2 | /30 | 2 |

Count the gateway too, which takes one address, and whatever is going to grow. With 6 slots for 5 servers, the gateway already leaves you no margin, and there I would ask for a /28.

## Assign from largest to smallest

This is the step that avoids overlaps. A subnet has to start on a multiple of its size. Place the large ones first and each of the following ones lands on a valid boundary by itself, with no gaps in between.

| Group | Subnet | First and last usable | Broadcast |
|---|---|---|---|
| Administration | 192.168.1.0/26 | .1 to .62 | .63 |
| Sales | 192.168.1.64/27 | .65 to .94 | .95 |
| Development | 192.168.1.96/28 | .97 to .110 | .111 |
| Servers | 192.168.1.112/29 | .113 to .118 | .119 |
| Link | 192.168.1.120/30 | .121 and .122 | .123 |

Everything from `.124` to the end is still free: one `192.168.1.124/30` and a whole `192.168.1.128/25`. Write it down as reserved. Adding a network there is far easier than renumbering one that is already in use.

## When the maths changes

On a point-to-point link you can use a `/31`, with both addresses usable, if both devices support it ([RFC 3021](https://www.rfc-editor.org/rfc/rfc3021)). In the cloud the opposite happens: AWS [reserves five addresses in every subnet](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html), the first four and the last one, so the table above falls short.

## Let Python do it

The `ipaddress` module ships with Python and does the split in a few lines. This snippet sorts the groups, picks the prefix and stops if they don't fit:

```python
import ipaddress

base = ipaddress.ip_network("192.168.1.0/24")
grupos = {"administracion": 50, "ventas": 25, "desarrollo": 12,
          "servidores": 5, "enlace": 2}

inicio = base.network_address
for nombre, equipos in sorted(grupos.items(), key=lambda g: g[1], reverse=True):
    bits = (equipos + 1).bit_length()  # room for the network and broadcast addresses
    red = ipaddress.ip_network(f"{inicio}/{32 - bits}")
    if not red.subnet_of(base):
        raise ValueError(f"No caben las subredes en {base}")
    print(nombre, red)
    inicio = red.broadcast_address + 1
```

It works as a check of what you did by hand. It knows nothing about gateways or growth: add them to each group before running it.

## Where to go next

Before choosing the base network, go over the [reserved IP ranges](reserved_ip_ranges.md). The version with the formulas and the detail of each subnet is on the [VLSM page of the documentation](https://docs.frikiteam.es/en/doc/networking/vlsm_profundidad/).
