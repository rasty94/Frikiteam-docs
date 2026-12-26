---
title: "What is listening on your server and which ports you should close"
description: "How to find out which program holds each port, check what is visible from outside and close what you don't need, without memorising a table."
updated: 2026-12-26
---

You install three or four services on a machine, a few months go by and one day you look at which ports it has open. Some of the numbers you don't remember opening. Before closing anything, you need to know what sits behind each one.

## Ask the machine

A port table tells you what usually goes on each number. Your server tells you what is really there:

```bash
sudo ss -tulpn
```

This lists the TCP and UDP ports in listening state, with the process that owns them. Without `sudo` you may not see the names of other users' processes.

Look at the local address. `127.0.0.1:5432` only serves the machine itself. `0.0.0.0:5432` or `[::]:5432` serve on any interface, and those are the ones you have to justify one by one.

## Put a name on the number

The ones you will run into most are 22 (SSH), 53 (DNS), 80 and 443 (web), 3306 (MySQL), 5432 (PostgreSQL) and 6379 (Redis). For the rest, your system already ships a list:

```bash
grep -w '9090/tcp' /etc/services
```

The [IANA registry](https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.xhtml) is the official reference. Neither one guarantees anything: any program can listen on any free port. If the name doesn't match what `ss` says, `ss` wins.

## Look from outside

A service that is listening is not necessarily reachable, because there may be a firewall in between. Check from another computer, and only against machines that are yours or that you have permission to scan:

```bash
nmap -p- servidor.example.com
sudo nmap -sU -p 53,123,161 servidor.example.com
```

The first one goes through every TCP port. The second tries a few UDP ones, which are slower and give more ambiguous results.

## What to close

First come the protocols that send credentials in clear text, such as Telnet (23) and FTP (21). Replace them with SSH and SFTP. Then whatever has no reason to be visible from the internet: databases, Redis, RDP (3389), VNC (5900) and the Docker API without TLS (2375), which hands control of the host to whoever reaches it. If you need to get into any of them from outside, do it through a VPN or an SSH tunnel.

With UFW, order matters. Allow SSH before enabling the firewall, or your remote session may be the last one:

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

If SSH runs on another port, use that one.

## The Docker trap

You can have UFW enabled and a container port open to the whole world. Docker [diverts that traffic before it goes through the UFW rules](https://docs.docker.com/engine/network/packet-filtering-firewalls/), so not having allowed it makes no difference. If only the machine itself uses the service, publish it on the local address:

```bash
docker run -d -p 127.0.0.1:5432:5432 -e POSTGRES_PASSWORD=cambia-esto postgres
```

And if only other containers use it, don't publish the port: sharing a network is enough.

When you are done, run the outside scan again. It is the only way to know you closed what you thought you closed. The commands are checked against the documentation and untested on any particular machine.

## Where to go next

To build the rules with finer control, see [nftables and fail2ban](../cybersecurity/nftables_fail2ban.md). The full port tables by type of service are on the [common ports page of the documentation](https://docs.frikiteam.es/en/doc/networking/tablas_puertos_comunes/).
