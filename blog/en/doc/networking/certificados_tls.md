---
title: "TLS certificates: which one to get and how not to find out late that it expired"
description: "DV, OV or EV, HTTP-01 or DNS-01, and renewal, which is where almost everything fails. What you need to put HTTPS on your services and forget about it."
updated: 2026-12-26
---

You open your service one morning and the browser greets you with a red screen. Nobody broke in and nothing broke: the certificate expired last night.

Getting a certificate today is free and takes a couple of minutes. The hard part is that it is still valid a year from now without you having to remember it.

## Which one to get

There are three types, and they differ in what the authority checks before signing:

- DV: that you control the domain. It is automatic.
- OV: also, that the organisation exists.
- EV: the same, with a more thorough review.

The encryption is identical in all three. And the famous green bar with the company name no longer exists: Chrome removed it from the address bar [in version 77](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/ev-to-page-info.md) and that information is now tucked away in the page info panel.

For a homelab, a blog or almost any API, get a DV. OV and EV make sense when a contract or an audit requires them.

## How you prove the domain is yours

With Let's Encrypt you usually choose between two challenges.

**HTTP-01** puts a file on your web server and Let's Encrypt reads it over port 80. If your service is public, it is the simplest one:

```bash
sudo certbot certonly --webroot -w /var/www/html \
  -d example.com -d www.example.com
```

**DNS-01** creates a TXT record in your zone. You need your DNS provider to have an API, but in exchange you don't have to open any port. That is why it is the right one for things that only live on your network. It is also the only one that works for wildcards:

```bash
sudo certbot certonly --dns-cloudflare \
  --dns-cloudflare-credentials /root/.secrets/cloudflare.ini \
  -d example.com -d '*.example.com'
```

Notice that I ask for both names. `*.example.com` covers `blog.example.com`, but not bare `example.com`, nor `api.blog.example.com`.

> The Cloudflare token in that file can change your DNS. Give it permission on that zone only and keep the file with `600` permissions.

## Renewal is where it breaks

Certbot renews by itself. What it doesn't do, unless you tell it, is notify your web server, which can keep serving the old certificate it holds in memory. You fix that with a *deploy hook*, which only runs when the renewal has succeeded:

```bash
sudo certbot renew --deploy-hook "systemctl reload nginx"
```

Before taking it for granted, rehearse it with `sudo certbot renew --dry-run`.

This is going to matter more and more, because certificates last less and less. Let's Encrypt will move its default profile from 90 to 64 days on 10 February 2027, and [will reach 45 in 2028](https://letsencrypt.org/2025/12/02/from-90-to-45). If you still renew by hand, you have little room.

## Let something else warn you

Let's Encrypt [stopped sending expiration emails](https://letsencrypt.org/2025/01/22/ending-expiration-emails) in June 2025. If you were counting on them, right now nobody is warning you.

Ask the server, not the file on disk, which certificate it is serving:

```bash
echo | openssl s_client -servername example.com -connect example.com:443 2>/dev/null \
  | openssl x509 -noout -enddate
```

So you don't have to do it by hand, [Uptime Kuma](../monitoring/uptime_kuma.md) watches the expiry of every website you add to it.

## If something fails

**`unable to get local issuer certificate`.** Your server is sending the certificate without the intermediate. In Nginx, point `ssl_certificate` to `fullchain.pem`, not `cert.pem`. It is a treacherous one, because many browsers hide it and the error only shows up with `curl` or from another application.

**The name doesn't match.** The domain you typed is not in the certificate. It is usually a missing `www`, or a two-level subdomain that the wildcard doesn't cover.

**Nginx warns that it is ignoring `ssl_stapling`.** Let's Encrypt [turned off OCSP](https://letsencrypt.org/2024/12/05/ending-ocsp) in August 2025. With its certificates those lines no longer do anything and you can delete them.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Keep going

If you have several domains behind a load balancer, see how to serve [multiple certificates with HAProxy](../haproxy/haproxy_multicertificado.md). The detail left out here (generating a CSR, HSTS, ciphers, Certificate Transparency) is on the [TLS certificates page in the documentation](https://docs.frikiteam.es/en/doc/networking/certificados_tls/).
