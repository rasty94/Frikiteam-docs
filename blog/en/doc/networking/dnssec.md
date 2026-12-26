---
title: "DNSSEC: what it protects, how to enable it and how not to lose your domain"
description: "Sign your domain with DNSSEC at a managed provider or with BIND, check that it works and turn it off without breaking resolution."
updated: 2026-12-26
---

Someone asks for your website's IP and gets an answer. How do they know it is yours and not one slipped into their resolver along the way? With plain DNS, they do not.

DNSSEC adds a signature to the answers. Your zone signs its records, the domain above (`.com`, `.es`) holds a fingerprint of your key, and so on up to the root. A validating resolver walks that chain and, if something does not add up, refuses to answer.

## What it does not do

It encrypts nothing. Whoever watches the traffic still sees what you ask. It does not protect the last leg either, between your machine and the resolver: that is what DNS over TLS or over HTTPS are for. And it does not replace your website's certificate.

What it prevents is cache poisoning with a forged answer. It is worth it on a public domain, especially if mail or services other people use hang from it, as long as you know how to switch it off.

## If a provider runs your DNS

This is the easiest route, and the one I would pick if you already use a provider that supports it. In [Cloudflare](https://developers.cloudflare.com/dns/dnssec/), for instance, you enable DNSSEC in the DNS settings and it gives you a DS record. You copy that DS into your registrar's panel, which publishes it in the zone above. The provider handles keys and re-signing.

The registrar step is the one people forget. Without the DS, your zone is signed but nobody has a reason to check it.

## If you serve your zone with BIND

Since BIND 9.16 there is no need to generate keys or sign by hand. You declare a policy:

```bind
zone "example.com" {
    type primary;
    file "/var/lib/bind/db.example.com";
    dnssec-policy default;
    inline-signing yes;
};
```

[`dnssec-policy`](https://bind9.readthedocs.io/en/latest/dnssec-guide.html) creates the key, signs the zone and refreshes the signatures. The `default` policy uses a single ECDSAP256SHA256 key that does not expire. On Debian, put the file in `/var/lib/bind`: `named` needs to write the signed version next to it.

```bash
sudo rndc reconfig
sudo rndc dnssec -status example.com
dig @127.0.0.1 example.com DNSKEY | dnssec-dsfromkey -f - example.com
```

The last command prints the DS you have to take to the registrar. Do it once the server is already answering with the signed zone, not before.

## Check that it validates

Ask a validating resolver and look for the `ad` (authenticated data) flag in the header:

```bash
dig @1.1.1.1 example.com SOA +dnssec
```

If `ad` shows up in `flags`, the chain is complete. To see the opposite case, `dig @1.1.1.1 www.dnssec-failed.org` asks for a domain broken on purpose and has to return `SERVFAIL`.

If you run the resolver yourself, the Unbound package on Debian already validates. In BIND it is `dnssec-validation auto;`.

## How it breaks

A DNSSEC failure is total. A DS that does not match your keys, or expired signatures, and for validating resolvers your domain stops existing: web, mail and everything else. From a non-validating resolver it keeps working, which is very confusing when you diagnose it. `dig +cd` (checking disabled) against a validating one settles it: if it answers with `+cd` and not without, the problem is DNSSEC.

There are two delicate moments. The first is moving to another DNS provider with the old DS still published. The second is turning DNSSEC off in the wrong order.

> To remove it, first delete the DS at the registrar and wait for its TTL to expire (check `dig DS example.com`, it is usually a matter of a day or two). Only then stop signing. The other way round you lose resolution.

Before changing providers, same order: remove the DS, wait, move, sign again.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Where to go next

If you do not have your zone set up yet, start with [your own DNS](dns_selfhosted.md). Record types, NSEC3 and key rotation are on the [DNSSEC documentation page](https://docs.frikiteam.es/en/doc/networking/dnssec/).
