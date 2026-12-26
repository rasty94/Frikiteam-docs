---
title: "TLS Certificates"
description: Validation types (DV, OV, EV), chains of trust and configuration best practices.
tags: ['networking', 'encryption', 'best-practices']

updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: intermediate
category: Networking
status: published
estimated_time: 16 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Networking fundamentals"
---

# TLS Certificates

TLS (Transport Layer Security) certificates let you authenticate servers and encrypt their communications. This document covers validation types, chains of trust and configuration.

## Basic TLS Concepts

### What is a TLS Certificate?

A TLS certificate is a digital document that binds a public key to an identity (domain, organization). The certificate key authenticates the server during the TLS handshake; traffic is encrypted with symmetric session keys.

### Certificate Components

- **Subject:** identity of the holder (CN, O, OU, etc.)
- **Issuer:** certificate authority (CA)
- **Validity Period:** validity dates
- **Public Key:** public key of the holder
- **Signature:** digital signature of the CA
- **Extensions:** additional information (SAN, etc.)

## Validation Types

All three types encrypt the same. What changes is what the CA checks before signing.

### DV (Domain Validation)

- **Validation:** control of the domain only
- **Process:** automatic with ACME (HTTP-01, DNS-01 or TLS-ALPN-01)
- **Cost:** free with Let's Encrypt

```bash
# DV with Let's Encrypt (HTTP-01)
certbot certonly --webroot -w /var/www/html -d example.com

# With DNS-01 (required for wildcards)
certbot certonly --dns-cloudflare \
  --dns-cloudflare-credentials /root/.secrets/cloudflare.ini \
  -d example.com -d '*.example.com'
```

### OV (Organization Validation)

- **Validation:** domain control and identity of the organization
- **Process:** the CA verifies the legal details before issuing

### EV (Extended Validation)

- **Validation:** like OV, with stricter verification of the entity
- **In the browser:** there is no special badge in the address bar; Chrome moved it to the page info panel [in version 77](https://chromium.googlesource.com/chromium/src/+/HEAD/docs/security/ev-to-page-info.md)

Nor does the lock mean a site is trustworthy: Chrome [replaced that icon in version 117](https://blog.chromium.org/2023/05/an-update-on-lock-icon.html) to avoid that confusion.

## Certificate Chains

### Chain Structure

```
Root CA
├── Intermediate CA 1
│   ├── Intermediate CA 2
│   │   └── Server Certificate
│   └── Server Certificate
└── Server Certificate
```

- **Root:** self-signed, lives in the system or browser trust store and has a long validity.
- **Intermediate:** signed by the root (or by another intermediate); it signs server certificates.
- **Server (leaf):** the one for your domain; names go in SAN.

### How long a certificate lasts

The [CA/Browser Forum rules](https://cabforum.org/working-groups/server/baseline-requirements/requirements/) cap public certificates at 200 days since 15 March 2026, 100 from March 2027 and 47 from March 2029. Let's Encrypt currently issues 90-day certificates, will move its default profile to 64 days on 10 February 2027 and [to 45 on 16 February 2028](https://letsencrypt.org/2025/12/02/from-90-to-45).

### Full Chain Configuration

#### Apache

```apache
# Since Apache 2.4.8, the intermediate goes in the same file
SSLCertificateFile /etc/ssl/certs/fullchain.pem
SSLCertificateKeyFile /etc/ssl/private/example.com.key
```

#### Nginx

```nginx
server {
    listen 443 ssl;
    http2 on;    # nginx 1.25.1+
    server_name example.com;

    ssl_certificate /etc/ssl/certs/fullchain.pem;
    ssl_certificate_key /etc/ssl/private/example.com.key;
}
```

#### Verify the Chain

```bash
# Show certificate contents
openssl x509 -in example.com.crt -text -noout

# Verify the chain (chain.pem holds the intermediates)
openssl verify -untrusted chain.pem example.com.crt

# Test the TLS connection
openssl s_client -connect example.com:443 -servername example.com
```

## Certificate Management

### Generating a CSR

With ACME you don't need this: certbot creates the key and the CSR. For a traditional CA, with an ECDSA key:

```bash
# ECDSA P-256 private key
openssl genpkey -algorithm EC -pkeyopt ec_paramgen_curve:P-256 -out example.com.key

# CSR with SAN
cat > san.cnf << EOF
[req]
distinguished_name = req_distinguished_name
req_extensions = v3_req
prompt = no

[req_distinguished_name]
C = ES
ST = Madrid
L = Madrid
O = Example Corp
CN = example.com

[v3_req]
keyUsage = digitalSignature
extendedKeyUsage = serverAuth
subjectAltName = @alt_names

[alt_names]
DNS.1 = example.com
DNS.2 = www.example.com
DNS.3 = api.example.com
EOF

openssl req -new -key example.com.key -out example.com.csr -config san.cnf
```

With an RSA key (`openssl genrsa -out example.com.key 2048`) use `keyUsage = digitalSignature, keyEncipherment`. The CA decides which extensions end up in the certificate.

### Automatic Renewal

Most certbot packages already schedule `certbot renew` (with a systemd timer or cron). What is usually missing is reloading the web server. Any executable in `/etc/letsencrypt/renewal-hooks/deploy/` [runs after every successful renewal](https://eff-certbot.readthedocs.io/en/stable/using.html):

```bash
printf '#!/bin/sh\nsystemctl reload nginx\n' | sudo tee /etc/letsencrypt/renewal-hooks/deploy/reload-nginx
sudo chmod +x /etc/letsencrypt/renewal-hooks/deploy/reload-nginx

# Rehearse the renewal
sudo certbot renew --dry-run
```

## Secure Configurations

### Protocols and ciphers

These are the values of the [Mozilla](https://ssl-config.mozilla.org/) intermediate profile, which work with both ECDSA and RSA certificates:

```nginx
ssl_protocols TLSv1.2 TLSv1.3;
ssl_ciphers ECDHE-ECDSA-AES128-GCM-SHA256:ECDHE-RSA-AES128-GCM-SHA256:ECDHE-ECDSA-AES256-GCM-SHA384:ECDHE-RSA-AES256-GCM-SHA384:ECDHE-ECDSA-CHACHA20-POLY1305:ECDHE-RSA-CHACHA20-POLY1305;
ssl_prefer_server_ciphers off;
```

If all your clients speak TLS 1.3, the modern profile is just `ssl_protocols TLSv1.3;`. TLS 1.0 and 1.1 are [deprecated](https://www.rfc-editor.org/rfc/rfc8996): don't enable them.

### OCSP Stapling

Let's Encrypt [shut down its OCSP service](https://letsencrypt.org/2024/12/05/ending-ocsp) in August 2025: with its certificates `ssl_stapling` does nothing and you can remove it. It only makes sense if your CA publishes an OCSP URL in the certificate. Check it like this (no output means there is none):

```bash
openssl x509 -noout -ocsp_uri -in cert.pem
```

### HSTS (HTTP Strict Transport Security)

```nginx
add_header Strict-Transport-Security "max-age=63072000; includeSubDomains" always;
```

`includeSubDomains` forces every subdomain to serve HTTPS, and the browser remembers it for the whole `max-age`. Start with a short value. `preload` and the [preload list](https://hstspreload.org/) are hard to undo.

### HPKP (Public Key Pinning), deprecated

HPKP has been removed from browsers. Use Certificate Transparency to detect mis-issuance.

## Monitoring and Alerts

Let's Encrypt [no longer sends expiration emails](https://letsencrypt.org/2025/01/22/ending-expiration-emails), so monitoring is up to you.

### Checking Certificates

```bash
# Check expiry
openssl x509 -enddate -noout -in cert.pem

# Check against a remote server
echo | openssl s_client -servername example.com -connect example.com:443 2>/dev/null | openssl x509 -noout -dates
```

To review the configuration of a public server there is the [SSL Labs test](https://www.ssllabs.com/ssltest/).

### Monitoring Script

```python
import socket
import ssl
import time


def days_left(hostname, port=443):
    context = ssl.create_default_context()
    with socket.create_connection((hostname, port), timeout=10) as sock:
        with context.wrap_socket(sock, server_hostname=hostname) as conn:
            cert = conn.getpeercert()
    return int((ssl.cert_time_to_seconds(cert["notAfter"]) - time.time()) // 86400)


# An expired or invalid certificate raises ssl.SSLCertVerificationError
print(days_left("example.com"))
```

### Alerts with Nagios/Icinga

```bash
# Plugin check_ssl_cert
/usr/lib/nagios/plugins/check_ssl_cert -H example.com -w 30 -c 7
```

## Common Problems and Solutions

### 1. Certificate Chain Issues

**Error:** `unable to get local issuer certificate`

**Solution:** serve the intermediate certificates (`fullchain.pem`)

### 2. Mismatched Domain

**Error:** `hostname mismatch`

**Solution:** check that the name is in the SAN

### 3. Expired Certificate

**Error:** `certificate has expired`

**Solution:** renew and reload the service

## Certificate Transparency

Certificate Transparency (CT) is a system of public logs to audit the certificates CAs issue. Certificates include SCTs (Signed Certificate Timestamps) as proof that they were logged.

```bash
# Show the SCTs in a certificate
openssl x509 -in cert.pem -noout -text | grep -A 5 "CT Precertificate SCTs"

# List certificates issued for your domain
curl "https://crt.sh/?q=example.com&output=json"
```

## Best Practices

1. Automate issuance and renewal with ACME, and reload the service with a deploy hook.
2. Watch expiry from outside the server itself.
3. Protect private keys and their backups.
4. Use ECDSA, or RSA with at least 2048 bits.
5. Enable HSTS once the whole site works over HTTPS.

## References

- [RFC 8446: The Transport Layer Security (TLS) Protocol Version 1.3](https://www.rfc-editor.org/rfc/rfc8446)
- [RFC 5280: Internet X.509 Public Key Infrastructure Certificate and Certificate Revocation List (CRL) Profile](https://www.rfc-editor.org/rfc/rfc5280)
- [RFC 6962: Certificate Transparency](https://www.rfc-editor.org/rfc/rfc6962)
- [CA/Browser Forum: Baseline Requirements](https://cabforum.org/working-groups/server/baseline-requirements/documents/)
- [RFC 8555: ACME](https://www.rfc-editor.org/rfc/rfc8555)
- [Let's Encrypt: documentation](https://letsencrypt.org/docs/)
- [Certbot: documentation](https://eff-certbot.readthedocs.io/en/stable/)
- [OpenSSL: manual pages](https://docs.openssl.org/master/man1/)
- [DNSSEC](dnssec.md)
- [Advanced HAProxy — Load Balancing, TLS and High Availability](../haproxy/haproxy_advanced.md)
- [Traefik](../traefik/traefik_base.md)
- [Kubernetes at Home: k3s, Ingress and cert-manager](../kubernetes/k3s_ingress_certmanager.md)
