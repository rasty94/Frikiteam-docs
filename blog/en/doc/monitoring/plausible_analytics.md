---
title: "Counting visits without cookies: Plausible on your server and what you have to maintain"
description: "Set up Plausible Community Edition from the official repository, behind your proxy, and know what to back up, what to update and what it lacks compared with the paid service."
updated: 2026-12-26
---

You have a small website and want to know what gets read and where people come from. Google Analytics will tell you, in exchange for cookies, a consent notice and a dashboard much bigger than your questions.

[Plausible](https://plausible.io/) counts visits without cookies. To tell visitors apart it builds an identifier from the IP and the browser with a salt that [is deleted every 24 hours](https://plausible.io/data-policy). According to its authors no consent banner is needed; if your case is sensitive, confirm it with whoever handles the legal side.

## Before you decide

You can pay for their service or install the Community Edition, which is free and open source. The version on your server [is released twice a year](https://plausible.io/self-hosted-web-analytics), filters bots less well and has no funnels or user journeys, among other things. Updates, backups and outages are yours.

If you only want the numbers and don't feel like maintaining another database, pay. If you already have a server with Docker and look after it, go ahead. They ask for at least 2 GB of RAM and a processor with SSE 4.2 or NEON, because of ClickHouse.

## Install it

The [official repository](https://github.com/plausible/community-edition) ships a ready-made `compose.yml`. Clone a specific version:

```bash
git clone -b v3.2.2 --single-branch https://github.com/plausible/community-edition plausible-ce
cd plausible-ce
```

Make it 3.2.2 or later. That version [fixes a remote code execution](https://github.com/plausible/analytics/releases/tag/v3.2.2) present since 2.1.0.

The configuration goes in a `.env` file:

```bash
echo "BASE_URL=https://stats.example.com" >> .env
echo "SECRET_KEY_BASE=$(openssl rand -base64 48)" >> .env
echo "HTTP_PORT=8000" >> .env
chmod 600 .env
```

The `compose.yml` publishes no ports. If you already have a reverse proxy on the machine, open 8000 locally only with a `compose.override.yml`:

```yaml
services:
  plausible:
    ports:
      - 127.0.0.1:8000:8000
```

Without the leading `127.0.0.1`, the dashboard would be exposed to the internet in clear text, and Docker usually bypasses `ufw` rules. With Caddy, the proxy is three lines:

```caddyfile
stats.example.com {
    reverse_proxy localhost:8000
}
```

Start it and open your domain:

```bash
docker compose up -d
```

The first time it asks you to create an account. Do it as soon as it is online. From then on registration is limited to invitations, which is the default.

This recipe has not been tried on a server: it follows the repository guide and its wiki.

## Put it on your website

Add the site in the dashboard and it will give you a snippet for the `<head>`. Copy the one your instance shows, not one from a tutorial. If your site runs on MkDocs Material, it goes in a custom analytics partial; the [documentation explains it](https://squidfunk.github.io/mkdocs-material/setup/setting-up-site-analytics/).

## What to back up

There are two databases and they are easy to mix up. PostgreSQL holds accounts and sites. The visits are in ClickHouse. A dump like this is useful, but it does not save your statistics:

```bash
docker compose exec -T plausible_db pg_dump -U postgres plausible_db > plausible.sql
```

For the visits, the simplest thing on a small install is to include the Docker volumes in the machine backup, with the containers stopped. And try restoring it once.

To update, `docker compose pull` is not enough, because the version is pinned. Follow the [upgrade guide](https://github.com/plausible/community-edition/wiki/Upgrade) and subscribe to the [releases](https://github.com/plausible/analytics/releases) on GitHub, which is how you will hear about the next security patch.

## Where to go next

The MkDocs integration, custom events and the Nginx configuration are on the [full documentation page](https://docs.frikiteam.es/en/doc/monitoring/plausible_analytics/). To know whether the site is down, which is a different question, look at [Uptime Kuma](uptime_kuma.md).
