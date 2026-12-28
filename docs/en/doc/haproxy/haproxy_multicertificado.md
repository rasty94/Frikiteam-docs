---
title: "HAProxy with several certificates on the same frontend"
description: "A single certificate in HAProxy does not cover several wildcards. How to serve multiple domains and subdomains with different certificates on the same frontend."
tags: ['networking', 'encryption', 'linux']
updated: 2026-12-28
difficulty: beginner
estimated_time: 3 min
category: Networking
status: published
last_reviewed: 2026-12-26
prerequisites: ["None"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# HAProxy with several certificates on the same frontend

As happens every day, you end up learning new things that help you tackle a problem.

## What was my adventure, and the problem?

I needed to run an S3 service behind HAProxy for load balancing, with multiple domains (and subdomains), and I was used to a configuration like this one:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs/certificate.pem
    mode http
    default_backend s3_nodes
```

What is the problem with this configuration? As it stands, it loads only one certificate and, for example, a wildcard certificate only validates `*.domain.com`, not several different wildcards. In my case I had to serve multiple customer domains and subdomains as a white-label service, where each customer brings their own domain and certificate.

## What was the solution?

You can point HAProxy to a directory of certificates, and it picks the right one for each domain through SNI as requests come in:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs
    mode http
    default_backend s3_nodes
```

> `/etc/haproxy/certs` holds several certificates: for example, `frikiteam_es.pem` for the whole frikiteam.es domain, a second `dominioejemplo_es.pem`, and as many as you need.

I did run into another problem: the HAProxy I had installed was the latest version available for Ubuntu 20.04, 2.0.33. The 2.0 documentation already accepts a directory in `crt`, but in my case, although it showed no error when loading the configuration, it did not work properly. I never found the cause.

How did I solve it? Very simply: by moving from Ubuntu 20.04 to Ubuntu 22.04 with the [official Ubuntu Server upgrade guide](https://ubuntu.com/server/docs/how-to/software/upgrade-your-release/). Except for very specific configurations, the version in Ubuntu 22.04 (HAProxy 2.4) is fully compatible with the one in Ubuntu 20.04.

There are alternatives, of course, such as upgrading HAProxy from external repositories, but since Ubuntu 20.04 has reached the end of its standard support (see the [Ubuntu release cycle](https://ubuntu.com/about/release-cycle)), I preferred to upgrade and bring it up to date in every way.

I hope this helps with your geeky projects and that you have learned something new, as I did today.

More cases in the full [HAProxy](haproxy_base.md) guide.

## If no certificate matches

Checked with HAProxy 2.4 and 3.4: if the requested name matches no certificate, the first one loaded is served, and the directory is loaded in alphabetical order. With `strict-sni` at the end of the `bind` line, the connection is refused. The directory can only hold certificates: any other file, except hidden ones and the reserved extensions (`.key`, `.ocsp`…), makes the configuration invalid.

## References

- [HAProxy 2.0, `crt` in `bind`](https://docs.haproxy.org/2.0/configuration.html#5.1-crt): what it does when given a directory
- [Ubuntu release cycle](https://ubuntu.com/about/release-cycle)
