---
title: "Reverse DNS: who can change your IP's PTR and how to check it"
description: "Your domain points to the IP correctly, but the IP does not answer with your name. Why the PTR record is not changed where you think and what to ask your provider for."
updated: 2026-12-26
---

You put a mail server on a VPS, point `mail.example.com` at its IP and send the first message. It lands in spam or bounces. Among the possible causes there is one you can check in a minute: the IP, asked the other way round, does not answer with your name.

[Gmail requires valid forward and reverse DNS](https://support.google.com/a/answer/81126) from anyone who sends it mail, and [so does Yahoo](https://senders.yahooinc.com/best-practices/). Forward is the usual A record. Reverse is the PTR record, which goes from the IP to the name.

## Check both directions

First ask who the IP claims to be, then where that name points:

```bash
dig -x 203.0.113.25 +short       # expect mail.example.com.
dig mail.example.com A +short    # expect 203.0.113.25
```

`203.0.113.25` is an IP reserved for documentation; use yours. The two answers have to close the loop. A generic PTR from the provider, the kind with the IP itself inside the name, answers the first question but not with your domain. If you have IPv6 and send over it, repeat with the IPv6 address and the AAAA record.

## Why your zone does not help

The first reaction is to create the PTR in your domain's DNS panel. It may even let you, and nothing changes.

Reverse queries do not go through your domain. `dig -x 203.0.113.25` asks for `25.113.0.203.in-addr.arpa`, the IP written backwards under a special domain, and that branch is delegated according to who holds the address block. On a VPS or a home line, the owner of the block is the provider.

So the PTR is changed wherever they let you: a "reverse DNS" or "rDNS" field next to the IP in their panel, or a ticket. Before asking, create the A record and wait for it to resolve, because some panels check it and reject the change if it does not match. Ask for a single name per IP, the one your mail server uses to introduce itself.

To find out who controls the zone:

```bash
dig -x 203.0.113.25 +trace
```

The last `NS` lines are the servers answering for that block.

## When the zone is yours

On your private network the block is yours, so your own DNS serves the reverse zone. For `192.168.1.0/24` in BIND, you declare the zone with the first three octets reversed:

```
zone "1.168.192.in-addr.arpa" {
    type primary;
    file "/etc/bind/zones/db.192.168.1";
};
```

Inside the file each record carries only the last octet. The trailing dot on the name is mandatory; without it, BIND appends the zone to it.

```
$TTL 86400
@   IN SOA ns1.example.com. admin.example.com. (
        2026122601 3H 1H 1W 1D )
    IN NS  ns1.example.com.
10  IN PTR nas.example.com.
```

```bash
sudo named-checkzone 1.168.192.in-addr.arpa /etc/bind/zones/db.192.168.1
```

Validate like this before reloading, and bump the serial number on every change.

If you own a public block smaller than a `/24`, delegation needs the trick in [RFC 2317](https://www.rfc-editor.org/rfc/rfc2317), which your provider has to set up with you.

A correct PTR is not enough to get mail delivered: it is the prerequisite. The configuration on this page is untested on a server.

## Where to go next

The next step for mail is [SPF, DKIM and DMARC](spf_dkim_dmarc.md). The examples for IPv6 (`ip6.arpa`), PowerDNS and Windows DNS are on the [full PTR records page](https://docs.frikiteam.es/en/doc/networking/registros_ptr_zonas_inversas/).
