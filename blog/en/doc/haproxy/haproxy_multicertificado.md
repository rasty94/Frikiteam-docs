---
title: "HAProxy with several certificates on the same frontend"
description: "How to serve several customers' domains on one HAProxy frontend, each with its own certificate, and what happens when a name it doesn't know arrives."
updated: 2026-12-28
---

I needed to put an S3 service behind HAProxy as a white-label product: each customer comes in through their own domain and brings their own certificate. I was used to a configuration like this one:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs/certificate.pem
    mode http
    default_backend s3_nodes
```

It loads one certificate and that's it. A wildcard covers `*.domain.com`, but not the other customers' domains.

## A folder instead of a file

`crt` also takes a directory:

```haproxy
frontend S3
    bind *:80
    bind *:443 ssl crt /etc/haproxy/certs
    mode http
    default_backend s3_nodes
```

HAProxy loads every certificate it finds and picks one per connection based on the name the browser asks for, which travels in the TLS greeting (SNI). Adding a customer means dropping another file in the folder and reloading.

Each `.pem` holds the certificate, the intermediates and the private key, one after the other. With Let's Encrypt files it looks like this:

```bash
cat fullchain.pem privkey.pem > /etc/haproxy/certs/frikiteam_es.pem
chmod 600 /etc/haproxy/certs/frikiteam_es.pem
haproxy -c -f /etc/haproxy/haproxy.cfg && systemctl reload haproxy
```

You have to repeat this on every renewal. If you forget, HAProxy keeps serving the old certificate until it expires.

## What you get when no name matches

I tested it with HAProxy 2.4 and 3.4 and two certificates in the folder, `*.ejemplo.org` and `*.frikiteam.es`:

| Name requested | Certificate received |
|---|---|
| `s3.frikiteam.es` | `*.frikiteam.es` |
| `media.ejemplo.org` | `*.ejemplo.org` |
| `a.b.frikiteam.es` | `*.ejemplo.org` |
| `otro.net` | `*.ejemplo.org` |

The last two rows are the surprising ones. When nothing matches, HAProxy hands out the first certificate it loaded, and [it loads them in alphabetical order](https://docs.haproxy.org/3.4/configuration.html). The visitor gets a browser warning showing another customer's domain, which is exactly what you don't want to reveal in a white-label service.

To have it drop the connection instead of improvising, add `strict-sni`:

```haproxy
    bind *:443 ssl crt /etc/haproxy/certs strict-sni
```

With that, the last two connections in the table are refused. So are clients old enough not to send the name. There are very few left, but if you have any, check first.

## A wildcard only covers one level

There is another way to read the third row: `*.frikiteam.es` doesn't work for `a.b.frikiteam.es`. With S3 you run into this early, because many clients put the bucket name in front of the domain. If the service lives at `s3.domain.com`, buckets arrive as `photos.s3.domain.com`, and the certificate has to include `*.s3.domain.com`.

## Nothing else in that folder

HAProxy tries to load everything in it, except hidden files and a few reserved extensions such as `.key` or `.ocsp`. I left a `notas.txt` there to see what happened and the configuration stopped being valid: `unable to load certificate from file`. A server that has been running for months may fail to come up after a reboot because of a backup saved in the wrong place, so run `haproxy -c` after touching it.

## And if the folder doesn't work

It didn't work for me the first time. I had HAProxy 2.0.33, the latest version available for Ubuntu 20.04. Its documentation already accepts a directory in `crt` and it loaded without errors, but it didn't work properly, and I never found out why.

I solved it by moving to Ubuntu 22.04, which ships HAProxy 2.4, following the [official upgrade guide](https://ubuntu.com/server/docs/how-to/software/upgrade-your-release/). I could have installed a newer version from an external repository, but 20.04 had already reached the [end of its standard support](https://ubuntu.com/about/release-cycle) and I preferred to bring everything up to date.

To see which certificate each domain receives without opening a browser:

```bash
openssl s_client -connect HAPROXY_IP:443 -servername s3.frikiteam.es </dev/null 2>/dev/null \
  | openssl x509 -noout -subject -enddate
```

## Where to go next

If you don't have the certificates yet, start with [TLS certificates](../networking/certificados_tls.md). To spread traffic across several servers, [HAProxy in front of two servers](haproxy_base.md). And the short version of this case is in the [documentation](https://docs.frikiteam.es/en/doc/haproxy/haproxy_multicertificado/).
