---
title: "HAProxy in front of two servers: HTTPS and no traffic to the dead one"
description: "One frontend, one backend with a health check and the certificate in the format HAProxy expects. Just enough so that losing a server does not mean losing the service."
updated: 2026-12-26
---

Your application runs on one server, and the day it stops, everything stops. You start a second copy on another machine and the next question appears: which of the two does the domain point to, and what happens when one stops answering.

That is what HAProxy in front solves. It receives the HTTPS, spreads requests across both copies and stops sending them to the one that fails. We will build exactly that, with two servers at `10.0.0.11` and `10.0.0.12` listening on port 8080.

## Install it and say who gets the traffic

```bash
# Debian and Ubuntu
sudo apt install haproxy

# RHEL and Rocky
sudo dnf install haproxy
```

The package already ships an `/etc/haproxy/haproxy.cfg` with its `global` and `defaults` sections. Keep them, remove any example `frontend` and `backend`, and append:

```cfg
frontend web
  bind *:80
  default_backend app

backend app
  balance roundrobin
  option httpchk GET /healthz
  http-check expect status 200
  server app1 10.0.0.11:8080 check inter 3s fall 3 rise 2
  server app2 10.0.0.12:8080 check inter 3s fall 3 rise 2
```

The part that deserves attention is the two `httpchk` lines. With a bare `check`, HAProxy only looks at whether the port accepts connections, and an application that returns an error on every page still accepts them. So you ask for a URL and require a 200. If your application has no `/healthz`, use a lightweight path that only answers well when it is really healthy.

With `inter 3s fall 3`, a server leaves the rotation after three consecutive failures, about nine seconds. It comes back after two successes.

Validate before applying. And apply with `reload`, which lets open connections finish:

```bash
sudo systemctl enable --now haproxy
sudo haproxy -c -f /etc/haproxy/haproxy.cfg && sudo systemctl reload haproxy
```

## Adding HTTPS

HAProxy wants the certificate chain and the private key together in a single file. If you have a Let's Encrypt certificate, join them like this:

```bash
sudo mkdir -p /etc/haproxy/certs
sudo sh -c 'umask 077; cat /etc/letsencrypt/live/your-domain/fullchain.pem \
  /etc/letsencrypt/live/your-domain/privkey.pem > /etc/haproxy/certs/your-domain.pem'
```

The `umask 077` keeps the key from being readable by anyone. Bear in mind that this is a copy: when the certificate renews, you have to generate it again and reload HAProxy, or you will keep serving the old one until it expires. Hook it into the renewal process from day one.

The `frontend` now looks like this:

```cfg
frontend web
  bind *:80
  bind *:443 ssl crt /etc/haproxy/certs/your-domain.pem alpn h2,http/1.1
  http-request redirect scheme https code 301 unless { ssl_fc }
  http-request set-header X-Forwarded-Proto https if { ssl_fc }
  option forwardfor
  default_backend app
```

Traffic arrives encrypted at HAProxy and goes from there to your servers over HTTP. The two headers tell the application what it can no longer see: that the user came in over HTTPS and from which IP. If you do not trust the network between the balancer and the servers, you will have to encrypt that leg too.

## Check that it does what you think

Stop the application on one of the two servers and keep requesting the site. After a few seconds, everything should answer from the other one. What HAProxy decided shows up in its logs:

```bash
journalctl -u haproxy -f
```

If it returns 503, no server is passing the check. Try `curl -i http://10.0.0.11:8080/healthz` from the balancer itself before touching the configuration. On RHEL and Rocky, also check whether SELinux is blocking the connection.

One thing this setup does not fix: HAProxy is now the only door. If that machine goes down, it does not matter how many copies sit behind it. That is what a keepalived pair is for, and it deserves its own session.

And if the application keeps the session in memory, users will lose it when they move from one server to the other. The clean way is to move the session out, to a database or Redis.

Rehearse the configuration before putting it in front of anything that matters.

## Where to go next

Once this works, read [what to do when a server is broken but looks healthy](haproxy_advanced.md). If you serve several domains over HTTPS, there is [several certificates on the same frontend](haproxy_multicertificado.md). ACLs, persistence and logs are in the [HAProxy page of the documentation](https://docs.frikiteam.es/en/doc/haproxy/haproxy_base/).
