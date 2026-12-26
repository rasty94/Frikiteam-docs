---
title: "Uptime Kuma: find out your site is down before someone messages you"
description: "Set up Uptime Kuma 2 on a separate machine, choose the right monitor, watch your nightly backups and make sure the alert arrives."
updated: 2026-12-26
---

You find out the service is down because someone sends you a message. Building metrics, dashboards and alerting to know whether a website answers is too much, and a `curl` in cron tells nobody and keeps no history.

Uptime Kuma fills that gap: an application with a web interface that checks every so often whether things answer and warns you when they stop. It will not tell you why the CPU is at 100 %. That is what [metrics](observability_stack.md) are for. I run it alongside Zabbix, Nagios and Checkmate, which warn me about memory, network and so on.

## Put it somewhere else

Before the container, decide where it goes. If it runs on the same machine as what it watches and that machine dies, it takes the watcher with it and nobody hears. Another machine, another network or even another provider.

```yaml
services:
  uptime-kuma:
    image: louislam/uptime-kuma:2
    container_name: uptime-kuma
    restart: unless-stopped
    volumes:
      - ./uptime-kuma-data:/app/data
    ports:
      - "127.0.0.1:3001:3001"
```

The port only listens locally so that your [TLS proxy](../traefik/traefik_base.md) publishes it. The proxy has to forward WebSocket; if the page loads and stays on "connecting", that is it. The data folder must be on a local disk, because [over NFS the SQLite database can get corrupted](https://github.com/louislam/uptime-kuma/wiki/%F0%9F%94%A7-How-to-Install).

If you have a 1.x install, do not change the tag lightly. The [migration to 2](https://github.com/louislam/uptime-kuma/wiki/Migration-From-v1-To-v2) converts the history, can take hours and must not be interrupted. Copy the data directory first.

The first user to arrive gets the administrator account, so create it before exposing anything. Then turn on two-factor authentication in *Settings → Security*.

## The alert first, the monitors later

Set up a channel in *Settings → Notifications* (Telegram, email, Discord, a webhook) and use the test button. A monitor with no alert is only good for looking at.

Mark it as *Default enabled* so that new monitors use it. For critical things I would set two independent channels: if what goes down is the mail server, the email alert does not arrive.

## Which monitor to add

For a website or an API, HTTP(s). It also watches certificate expiry. If your application returns a 200 with an error inside the page, use the keyword variant and look for a text that only appears when all is well. For a database or SSH the TCP port is enough.

Set one or two retries before calling something down. A lost packet should not wake you. And for planned restarts use a maintenance window instead of pausing monitors by hand, which you then forget to turn back on.

## The backup that stopped running

It is the easiest monitor to overlook. With the *Push* type the direction is reversed: your script calls Uptime Kuma when it finishes well, and if the interval passes with no news, the alarm goes off.

```bash
# At the end of the backup script, only if everything went well
curl -fsS "https://status.ejemplo.com/api/push/<token>?status=up&msg=OK" > /dev/null
```

A check from outside would never notice that the cron job has not run for a week.

## If you show the status to others

You can create a public page at `/status/<slug>` with the monitors you choose. Give them names such as "Mail" or "Web" and leave machine names and IPs out.

## Look after the watcher too

Everything lives in the data directory, including the tokens of your channels, so the copy is sensitive material. The safe way to take it is cold:

```bash
docker compose stop uptime-kuma
tar -czf uptime-kuma-$(date +%F).tar.gz uptime-kuma-data
docker compose start uptime-kuma
```

Get it off the machine. And if you can, have another external monitor watch this one, because its silence looks a lot like everything being fine.

## Where to go next

The [full Uptime Kuma page](https://docs.frikiteam.es/en/doc/monitoring/uptime_kuma/) has the Traefik labels, the Prometheus integration and the table of errors. For the backups you are going to watch, see [restic and Borg](../backups/restic_borg.md).
