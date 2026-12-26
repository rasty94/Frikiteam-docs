---
title: "nftables and fail2ban: close the door without locking yourself out"
description: "A firewall that only lets in what's needed, a safety net so you don't lose SSH, and a fail2ban jail that is actually watching."
updated: 2026-12-26
---

You open SSH to the internet and login attempts soon show up in the logs. The firewall can't stop them all, because you need that port open. fail2ban alone isn't enough either: it acts on what has already arrived.

Each does half the job. nftables decides what can arrive and fail2ban who no longer may. The hard part is making them fit, without locking yourself out of your own server while you set it up.

## What gets in

The whole ruleset is one file, `/etc/nftables.conf`, loaded in one go. This one lets anyone reach the web and SSH:

```nft
#!/usr/sbin/nft -f
flush ruleset

table inet filter {
    chain input {
        type filter hook input priority filter; policy drop;

        ct state established,related accept
        ct state invalid drop
        iif lo accept

        ip protocol icmp icmp type { echo-request, destination-unreachable, time-exceeded } accept
        ip6 nexthdr icmpv6 accept

        tcp dport { 22, 80, 443 } accept
    }

    chain forward { type filter hook forward priority filter; policy drop; }
    chain output  { type filter hook output priority filter; policy accept; }
}
```

> `flush ruleset` deletes every table, not only yours. On a server with Docker it takes Docker's rules with it, and the `forward` chain with `drop` cuts container traffic. This example is for a machine without containers.

`policy drop` means that what isn't written doesn't pass. The `established` rule goes first because it is the one that handles almost every packet. And don't block ICMP entirely: without `destination-unreachable`, MTU discovery breaks and connections hang [when moving large packets](../networking/mtu_mss_values.md).

If you only need to get in from your LAN or VPN, even better: remove 22 from that list and add `ip saddr { 192.168.1.0/24, 10.8.0.0/24 } tcp dport 22 accept` with your networks.

## Apply it without locking yourself out

Loading, over SSH, a firewall that doesn't allow your SSH is the classic mistake. Before applying it, schedule the way back:

```bash
sudo nft -c -f /etc/nftables.conf     # validates without applying

(echo 'flush ruleset'; sudo nft list ruleset) | sudo tee /root/nft-backup.conf >/dev/null
sudo systemd-run --on-active=120 --timer-property=AccuracySec=1s \
  --unit=nft-vuelta-atras nft -f /root/nft-backup.conf

sudo nft -f /etc/nftables.conf
```

Now open a new SSH session. The one you already had stays alive even if the rules are wrong, so it proves nothing. If the new one gets in, cancel the restore and enable the service for the next boot:

```bash
sudo systemctl stop nft-vuelta-atras.timer
sudo systemctl enable nftables
```

If it doesn't, wait two minutes and the previous ruleset comes back.

## Who stops getting in

This is where old guides fail. Put this in `/etc/fail2ban/jail.local`:

```ini
[DEFAULT]
backend            = systemd
banaction          = nftables
banaction_allports = nftables[type=allports]
bantime  = 1h
findtime = 10m
maxretry = 5
ignoreip = 127.0.0.1/8 ::1 192.168.1.0/24

[sshd]
enabled = true
mode    = aggressive

[recidive]
enabled  = true
backend  = auto
logpath  = /var/log/fail2ban.log
bantime  = 1w
findtime = 1d
maxretry = 3
```

`backend = systemd` makes it read the journal. Since Debian 12 rsyslog isn't installed by default, and a jail looking for `/var/log/auth.log` stops fail2ban from starting. `banaction` puts bans in nftables rather than in the iptables compatibility layer. In `ignoreip`, put your admin network before anything else.

`recidive` punishes repeat offenders: three bans in a day and they're out of every port for a week. It has `backend = auto` because it reads a file. If it inherits `systemd`, it [ignores `logpath`](https://github.com/fail2ban/fail2ban/blob/1.1.0/fail2ban/client/jailreader.py) and watches a journal where, with the default configuration, the bans aren't.

## Check that it is watching

A green service is not enough.

```bash
sudo fail2ban-client status sshd
sudo nft list table inet f2b-table
sudo fail2ban-client set sshd unbanip 203.0.113.7
```

The first shows the failures detected. If after hours exposed to the internet the total is still 0, the jail isn't reading anything. The second, the bans as seen by the firewall (the table appears with the first ban). The third is for when the banned one is you or a forgetful colleague. If you reload nftables, restart fail2ban afterwards: your `flush ruleset` deletes its table too.

And what really takes password attacks off the table is [not allowing passwords over SSH](../linux/ssh_security.md). With keys, fail2ban is left to reduce noise.

Configuration checked against the fail2ban 1.1 documentation and code, not tried on a machine for this article: the two-minute way back is not optional.

## Read next

Sets with expiry, filters for your own services and a troubleshooting table are on the [full documentation page](https://docs.frikiteam.es/en/doc/cybersecurity/nftables_fail2ban/). If you're still torn between UFW, iptables and nftables, see [network firewall](firewall_red.md).
