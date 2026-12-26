---
title: "Zabbix 8.0 on Debian 13: your first monitored host and an alert that arrives"
description: "Install the server with PostgreSQL and Nginx, connect an encrypted agent 2 in active mode, apply the official template and get it to notify you."
updated: 2026-12-26
---

A dozen machines, a managed switch, a NAS. One day a disk fills up and you find out when a service no longer starts. Watching dashboards is not a plan: you need something to write to you.

Zabbix puts the agent, the database, the alerts and the templates into one system, configured from the web. I would pick it when what you watch is machines and network gear. For applications that already expose metrics [Prometheus](observability_stack.md) fits better, and to know only whether a website answers, [Uptime Kuma](uptime_kuma.md).

This walkthrough ends with one monitored host and an alert on your phone or in your inbox. The commands have not been tested on a machine; they were checked against the packages and the official documentation.

## The server

Use the Zabbix repository, because Debian's lags behind. [8.0 is the current LTS](https://www.zabbix.com/life_cycle_and_release_policy).

```bash
wget https://repo.zabbix.com/zabbix/8.0/release/debian/pool/main/z/zabbix-release/zabbix-release_latest_8.0+debian13_all.deb
sudo dpkg -i zabbix-release_latest_8.0+debian13_all.deb
sudo apt update
sudo apt install zabbix-server-pgsql zabbix-frontend-php php8.4-pgsql \
  zabbix-nginx-conf zabbix-sql-scripts zabbix-agent2 postgresql
```

Create the database and load the schema. It takes a while; if errors show up, the usual cause is having loaded it twice.

```bash
sudo -u postgres createuser --pwprompt zabbix
sudo -u postgres createdb -O zabbix zabbix
zcat /usr/share/zabbix/sql-scripts/postgresql/server.sql.gz | sudo -u zabbix psql zabbix
```

Put the password you chose in `DBPassword`, inside `/etc/zabbix/zabbix_server.conf`. In `/etc/zabbix/nginx.conf`, uncomment `listen` and `server_name`:

```nginx
server {
        listen          8080;
        server_name     zabbix.home.arpa;
        root    /usr/share/zabbix/ui;
        # ...
}
```

```bash
sudo systemctl restart zabbix-server zabbix-agent2 nginx php8.4-fpm
sudo systemctl enable zabbix-server zabbix-agent2 nginx php8.4-fpm
```

Open port 8080 in the browser and follow the wizard. The initial user is `Admin` with password `zabbix`. Change it before doing anything else, and do not put the console on the internet without a VPN or similar: scripts can be run on your servers from there.

## The agent on the monitored machine

Add the same repository and install `zabbix-agent2`. I would use active mode: the agent is the one calling the server, so you only have to open 10051 on the server.

Traffic is unencrypted by default. Generate a pre-shared key and let only the agent read it:

```bash
openssl rand -hex 32 | sudo tee /etc/zabbix/zabbix_agent2.psk > /dev/null
sudo chown root:zabbix /etc/zabbix/zabbix_agent2.psk
sudo chmod 640 /etc/zabbix/zabbix_agent2.psk
```

In `/etc/zabbix/zabbix_agent2.conf`:

```ini
Server=192.0.2.10
ServerActive=192.0.2.10
Hostname=web-01
TLSConnect=psk
TLSAccept=psk
TLSPSKIdentity=web-01
TLSPSKFile=/etc/zabbix/zabbix_agent2.psk
```

Restart `zabbix-agent2`. The `Hostname` has to match, letter for letter, the one you are going to type in the web UI, capitals included. It is the silliest mistake and the most common one.

## Adding the host

In the web UI, create a host named `web-01`, give it a group and link the `Linux by Zabbix agent active` template. In the *Encryption* tab, tick PSK and repeat the identity and the key.

There is nothing left to create by hand. The template brings the items, the triggers and the discovery of disks and interfaces, so it will watch `/var` without being told. Thresholds are tuned with macros on the host, such as `{$VFS.FS.PUSED.MAX.WARN}`. Do not edit the official template: you would lose the changes when updating it.

If later you want something of your own, a trigger is an expression over the collected data:

```text
avg(/web-01/system.cpu.util,10m)>90
```

That is, CPU above 90 % on average for ten minutes.

## The alert

This is where many people believe Zabbix "does not work": they see the problem on screen and receive nothing. Three pieces are needed. The *media type* is the channel (email, Telegram, a webhook), and many come predefined in *Alerts → Media types*. The user needs that channel assigned, with the severities they want to receive. And an *action* joins problems to the user; check that it exists and is enabled.

Test it by stopping the agent and waiting for the availability problem to fire. If it shows up and nothing arrives, *Reports → Action log* says whether sending was attempted and what error it returned.

## If the host is red or has no data

With an active agent, look first at the `Hostname` and at whether the machine reaches 10051 on the server. Then the identity and the PSK key. With passive checks, make sure `Server=` includes the server's IP and that the server reaches 10050.

Once you have a few hosts, think about the database, which grows with every item: longer intervals for what changes slowly and fewer days of history. And back up the database and `/etc/zabbix/`.

## Where to go next

The [full Zabbix page](https://docs.frikiteam.es/en/doc/monitoring/zabbix/) covers SNMP, proxies for other sites, discovery and TimescaleDB. Before trusting the database backup, run a [restore drill](../backups/restore_drill.md).
