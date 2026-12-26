---
title: "Your own DNS at home: a resolver, a zone and no more hand-edited /etc/hosts"
description: "How to run DNS for your network with Unbound and BIND, why it pays to keep them apart, and the mistakes that leave everyone without resolution."
updated: 2026-12-26
---

You move a service to another IP and half the house keeps pointing at the old one. Your laptop has a line in `/etc/hosts` you had forgotten about, the router holds another, and the NAS does its own thing. Or your ISP's DNS goes down for a while and it looks like the internet is gone, although the line is fine.

Running your own DNS fixes that. The thing to know before you start is that "a DNS server" is really two different jobs.

## Two services, not one

The resolver is what your machines ask. It can look up any name and it caches the answers. The authoritative server owns your internal zone: it answers only for its own names, and it is where you edit them.

You can put both in one program, and on a small network it works. I would still split them. An authoritative server should not look anything up for anyone, a resolver should not be open to the internet, and this way each one is locked down. Also, editing a record does not force you to restart the thing the whole house depends on.

In the examples, the resolver is `192.168.10.2` (Unbound), the authoritative server `192.168.10.3` (BIND) and the zone, `lab.ejemplo.org`.

## The resolver

On Debian or Ubuntu, install `unbound` and put this in a file of its own:

```yaml
# /etc/unbound/unbound.conf.d/resolutor.conf
server:
    interface: 127.0.0.1
    interface: 192.168.10.2
    access-control: 127.0.0.0/8 allow
    access-control: 192.168.10.0/24 allow
    private-address: 192.168.0.0/16
    private-domain: "lab.ejemplo.org"
    # only if ejemplo.org is DNSSEC signed and your internal zone is not
    domain-insecure: "lab.ejemplo.org"

stub-zone:
    name: "lab.ejemplo.org."
    stub-addr: 192.168.10.3
```

It looks like YAML and it is not, it is Unbound's own format. `access-control` decides who may ask: without the line for your network, clients get `REFUSED`. `private-address` drops outside answers that point at private IPs, and `private-domain` makes the exception for your zone. And `stub-zone` is [the right one when the target is authoritative](https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound.conf.html); `forward-zone` is meant for forwarding to another resolver.

Before restarting, always `unbound-checkconf`. A broken file leaves the network without DNS.

## The zone

In BIND, the line that matters is `recursion no`:

```text
// /etc/bind/named.conf.options
options {
    directory "/var/cache/bind";
    listen-on { 192.168.10.3; };
    recursion no;
    allow-query { 192.168.10.0/24; };
    allow-transfer { none; };
};

// /etc/bind/named.conf.local
zone "lab.ejemplo.org" {
    type primary;
    file "/etc/bind/zones/db.lab.ejemplo.org";
};
```

And the zone is a text file:

```text
$TTL 1h
@   IN  SOA ns1.lab.ejemplo.org. hostmaster.lab.ejemplo.org. (
            2026122601  ; serial
            1h 15m 1w 5m )

    IN  NS  ns1.lab.ejemplo.org.

ns1     IN  A     192.168.10.3
nas     IN  A     192.168.10.20
grafana IN  CNAME nas
```

Two things break again and again. A full name without the trailing dot gets the zone appended, so you end up with `ns1.lab.ejemplo.org.lab.ejemplo.org`. And the serial has to go up on every change, or the day you add a secondary it will keep the old data.

```bash
named-checkzone lab.ejemplo.org /etc/bind/zones/db.lab.ejemplo.org
sudo rndc reload
dig @192.168.10.2 nas.lab.ejemplo.org +short
```

If you change a record and clients still see the previous one, that is the resolver's cache. With [Unbound's remote control](https://unbound.docs.nlnetlabs.nl/en/latest/manpages/unbound-control.html) enabled, `unbound-control flush nas.lab.ejemplo.org` clears it.

## Do not call your network .local

This is the most baffling trap. `.local` is reserved for mDNS, and macOS, Avahi or `systemd-resolved` ask for those names over multicast, bypassing your DNS. The result: `dig nas.local` answers and `ping nas.local` is slow or fails.

Use a subdomain of a domain you own. If you have none, there is [`home.arpa`](https://www.rfc-editor.org/rfc/rfc8375), reserved for exactly this. With Unbound add `local-zone: "home.arpa." nodefault`, because by default it answers that zone itself.

## Hand it out, and not just one

DHCP is what tells machines whom to ask. With dnsmasq:

```ini
dhcp-option=option:dns-server,192.168.10.2,192.168.10.5
dhcp-option=option:domain-search,lab.ejemplo.org
```

Note there are two. `192.168.10.5` is a second, identical Unbound on another machine. There is nothing to replicate. And if your DNS lives in a VM inside a cluster, keep the nodes in `/etc/hosts` too: a cluster that needs DNS to start its DNS is a bad place to be.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Where to go next

To give your internal services valid HTTPS with that domain, see [TLS certificates](certificados_tls.md). The secondary with TSIG, PowerDNS, split-horizon and the Proxmox and Kubernetes integration are on the [full self-hosted DNS page](https://docs.frikiteam.es/en/doc/networking/dns_selfhosted/).
