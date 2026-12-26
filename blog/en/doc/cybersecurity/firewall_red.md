---
title: "UFW on a Linux server: order matters and Docker goes its own way"
description: "How to leave open only what you need with UFW without cutting your own SSH session, and why ports published by Docker ignore it."
updated: 2026-12-26
---

You bring up a server, install a database to try something and weeks later find out it has been listening to the internet the whole time. Nobody opened it on purpose: nobody closed it.

A firewall on the server itself turns the situation around. Everything incoming stays closed and you open what you need. On Ubuntu and Debian the comfortable way to do it is UFW.

## First of all, see what is listening

```bash
sudo ss -tulnp
```

Each line is an open port and the program behind it. Anything shown on `0.0.0.0` or `[::]` is serving on every interface. If something is only used by the machine itself, it is best to configure it to listen on `127.0.0.1` and not even depend on the firewall.

## Rules first, then switch it on

```bash
sudo apt install ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
```

`enable` goes last on purpose. UFW denies incoming traffic by default, so if you turn it on over SSH before allowing SSH, the next connection no longer gets in. If your SSH runs on another port, allow that number, because `allow ssh` only opens 22.

When you are done, open a second session without closing the first. If it doesn't get in, you can still fix it.

If you have a fixed IP, or a VPN, you can tighten further and accept SSH only from there:

```bash
sudo ufw allow from 192.168.1.100 to any port 22 proto tcp
```

Remember to delete the general rule afterwards (`sudo ufw delete allow ssh`), or the restriction is worthless. If SSH has to be open to anyone, `sudo ufw limit ssh` slows down whoever tries too many times in a row.

## The Docker hole

This is where most people get overconfident. You publish a container with `-p 8080:80`, see that UFW has no rule for 8080 and assume it is closed. It isn't. Docker writes its own rules and [traffic to a published port is diverted before it reaches the UFW ones](https://docs.docker.com/engine/network/packet-filtering-firewalls/). Not even `ufw deny 8080` stops it.

The simplest thing is not to publish outwards what must not be seen from outside:

```bash
docker run -d -p 127.0.0.1:8080:80 nginx
```

In front of it you put a reverse proxy that serves on 443 and talks to that local port. In Docker releases older than 28.0.0, [other hosts on the same local network could reach](https://docs.docker.com/engine/network/port-publishing/) a port published this way, so keep it up to date. If you need to filter by source a port that is public, Docker reserves the `DOCKER-USER` chain for that.

## When I wouldn't use UFW

For a standalone server with four rules, UFW is enough. If the machine acts as a router, or you need address sets and rules that read like a file, I would write nftables directly. Bear in mind then that a final rule that drops everything also takes ICMPv6 with it, and without it IPv6 stops working. Either way, pick a single tool per machine.

An intrusion detector such as Suricata or Zeek is a different layer: it watches the traffic you let through. I would add it after the ports are in order and there is someone who is going to read the alerts.

Commands checked against the documentation and not tested on a machine. The first time, do it where you have a console besides SSH.

## Where to go next

If you also want repeat offenders blocked automatically, continue with [nftables and fail2ban](nftables_fail2ban.md). The iptables and nftables rules, Suricata, Zeek and Kubernetes NetworkPolicies are on the [firewall page in the documentation](https://docs.frikiteam.es/en/doc/cybersecurity/firewall_red/).
