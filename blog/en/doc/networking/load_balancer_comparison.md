---
title: "HAProxy, NGINX or Traefik: look at where your servers come from"
description: "All three balance traffic. You choose by how they learn that there is a new backend and that another one has stopped working."
updated: 2026-12-26
---

You need to put something in front of your application to spread requests and serve HTTPS, and any of the usual three names will do. You look for a comparison, find tables with stars and requests-per-second figures, and you are none the wiser, because those figures are not about your application.

The question that does separate the three is a different one: how the list of servers behind changes, and who notices that one has failed.

## They are few and you know them: HAProxy

If your backends are machines with their own IP, which change when you change them, a hand-written list is the clearest thing. HAProxy is dedicated to balancing, works for plain TCP (a database, an LDAP) as well as HTTP, and actively checks every server:

```haproxy
backend app
  balance roundrobin
  option httpchk GET /health
  http-check expect status 200
  server web1 10.0.1.10:80 check
  server web2 10.0.1.11:80 check
```

Every few seconds it requests `/health` and removes whoever does not answer 200, whether there are users or not.

## NGINX already serves your site: stay

If NGINX is already in front serving files, caching or proxying, adding a group of servers takes four lines and you do not add another piece to maintain:

```nginx
upstream app {
    server 10.0.1.10:80 max_fails=3 fail_timeout=30s;
    server 10.0.1.11:80 max_fails=3 fail_timeout=30s;
}

server {
    listen 80;
    location / {
        proxy_pass http://app;
        proxy_set_header Host $host;
    }
}
```

The difference worth knowing up front: in the open source version the check is passive. NGINX learns that a server is failing when it fails a real request. [Active health checks](https://nginx.org/en/docs/http/ngx_http_upstream_hc_module.html) belong to the commercial version, NGINX Plus. For many sites passive is enough, because the request is retried on another server. If you need to detect the failure without anyone paying for it, that is where HAProxy wins.

On the other hand, cookie persistence, which for years was a reason to leave, [is now in the open source version](https://nginx.org/en/docs/http/ngx_http_upstream_module.html#sticky) since 1.29.6.

## Containers come and go: Traefik

When every deployment creates containers with new addresses, keeping the list by hand stops making sense. Traefik asks Docker or Kubernetes what is there and configures itself from labels:

```yaml
services:
  webapp:
    image: nginx:alpine
    labels:
      - "traefik.enable=true"
      - "traefik.http.routers.webapp.rule=Host(`app.example.com`)"
      - "traefik.http.services.webapp.loadbalancer.server.port=80"
      - "traefik.http.services.webapp.loadbalancer.healthcheck.path=/"
```

It also requests and renews Let's Encrypt certificates on its own. The price is that configuration ends up spread across the labels of each service, and that to discover them it needs access to the Docker socket. Mounting it read-only does not limit what can be asked through it, so treat it as administrator access to the machine.

With containers you declare in a file and that barely change, that automation adds less than it seems.

## What I would do

Fixed machines, or anything that is not HTTP, HAProxy. A site already going out through NGINX, NGINX. Docker with services that appear and disappear, Traefik. They are not exclusive: a pair of HAProxy at the entrance and Traefik inside each platform is common, although that is two things to operate and I would not build it without a reason.

Performance, if it really worries you, is measured with your application, your TLS and your hardware. All three usually have headroom to spare long before the backend behind them does.

The snippets come from the documentation and have not been tested on a machine. Validate each one with its own tool before reloading anything.

## Where to go next

To build the first, [HAProxy in front of two servers](../haproxy/haproxy_base.md). For the last, [Traefik with HTTPS](../traefik/traefik_base.md). The comparison table and the long configurations are still on the [documentation page](https://docs.frikiteam.es/en/doc/networking/load_balancer_comparison/).
