---
title: DNSSEC
tags: ['networking', 'cybersecurity', 'encryption']
description: DNS Security Extensions to authenticate DNS data, avoid cache poisoning, and prove non-existence.
updated: 2027-01-02
last_reviewed: 2026-12-26
difficulty: intermediate
category: Networking
status: published
estimated_time: 12 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Networking fundamentals"
---

# DNSSEC (Domain Name System Security Extensions)

DNSSEC extends DNS with origin authentication, data integrity, and authenticated denial of existence, preventing cache-poisoning attacks.

## Why DNSSEC?

Traditional DNS lacks:

- **Authentication:** Verify the response comes from an authorized server.
- **Integrity:** Ensure data has not been modified.
- **Authenticated denial:** Prove that a name does not exist.

DNSSEC solves this with public-key cryptography.

## Core Components

- **ZSK (Zone Signing Key):** Signs zone records (shorter rotation).
- **KSK (Key Signing Key):** Signs ZSK and DS records (rotates less frequently).
- **DS (Delegation Signer):** Hash of the KSK published in the parent zone to chain trust.

## How DNSSEC Validation Works

1. **DNS query:** Client asks for `www.example.com`.
2. **Signed response:** Server returns RRsets plus `RRSIG`.
3. **Chain validation:**
   - Validate `RRSIG` using public key in `DNSKEY`.
   - Validate `DS` in the parent zone.
   - Follow the chain of trust to the root.
4. **Outcome:** Authenticated data or validation failure.

## DNSSEC Record Types

| Record | Purpose | Description |
|--------|---------|-------------|
| DNSKEY | Public keys | Contains public ZSK and KSK |
| RRSIG | Signatures | Signatures over RRsets |
| NSEC | Denial of existence | Lists next existing name |
| NSEC3 | Denial of existence | Hashed version of NSEC |
| DS | Delegation Signer | Links parent and child zones |
| CDS/CDNSKEY | Key change automation | Automates DS updates |

## Enabling DNSSEC in BIND9

With BIND 9.16 or later, signing is declared with [`dnssec-policy`](https://bind9.readthedocs.io/en/latest/dnssec-guide.html): `named` generates the keys, signs and refreshes the signatures on its own.

```text
zone "example.com" {
    type primary;
    file "/var/lib/bind/db.example.com";
    dnssec-policy default;
    inline-signing yes;
};
```

The `default` policy uses a single ECDSAP256SHA256 key (CSK) that does not expire. On Debian, keep the zone in `/var/lib/bind`, where `named` can write.

```bash
named-checkconf
sudo rndc reconfig
sudo rndc dnssec -status example.com

# Get the DS for the registrar
dig @127.0.0.1 example.com DNSKEY | dnssec-dsfromkey -f - example.com
```

Publish that DS at the registrar once the zone is already served signed. A DS that does not match your keys leaves the domain in `SERVFAIL` for anyone who validates.

!!! warning "To turn DNSSEC off"
    First remove the DS at the registrar and wait for its TTL to expire. Only then stop signing (in BIND, with `dnssec-policy insecure`). The other way round, the domain stops resolving.

## Validating on the Client Side

The resolver validates, not `resolv.conf`: pointing at a validating resolver only protects you if the path to it is trusted.

#### In BIND

```text
options {
    dnssec-validation auto;
};
```

#### In Unbound

```text
server:
    auto-trust-anchor-file: "/var/lib/unbound/root.key"
```

The Debian package already ships it configured.

### Validation Checks

```bash
# A validating resolver answers SERVFAIL
dig @127.0.0.1 www.dnssec-failed.org

# See keys and signatures
dig example.com DNSKEY +dnssec
dig example.com A +dnssec
```

## NSEC vs NSEC3

- **NSEC:** Lists the next existing name; simple and efficient but allows zone enumeration.
- **NSEC3:** Uses hashed names; prevents easy enumeration with extra overhead.

```text
www.example.com. NSEC mail.example.com. A RRSIG NSEC
7P5G...example.com. NSEC3 1 0 0 - NEXT-HASHED-NAME
```

## Key Rotation

### ZSK Rotation
1. Generate new ZSK.
2. Publish alongside the old one and sign.
3. Wait for TTL to expire.
4. Remove old ZSK.

### KSK Rotation
1. Generate new KSK.
2. Add it to the zone, sign the DNSKEY set and wait for its TTL.
3. Create the new DS.
4. Replace the DS in the parent zone.
5. Wait for the old DS TTL to expire.
6. Remove old KSK.

## Monitoring and Troubleshooting

### Diagnostic Commands
```bash
# BIND stores the signed zone in raw format; -z because the default policy uses a single key
sudo rndc sync example.com
dnssec-verify -z -I raw -o example.com /var/lib/bind/db.example.com.signed
dig @127.0.0.1 example.com A +dnssec
delv example.com
```

### Simple Health Script
```bash
#!/bin/bash
# Fails if a validating resolver does not return an authenticated answer (ad flag)
DOMAIN="example.com"
if dig @1.1.1.1 "$DOMAIN" SOA +dnssec | grep -q "flags:[^;]* ad"; then
    echo "DNSSEC OK"
else
    echo "DNSSEC issues on $DOMAIN"
    exit 1
fi
```

### Common Problems
- **SERVFAIL:** Validation error; check keys and signatures.
- **Missing DS:** Not published at registrar; publish DS.
- **Expired signatures:** RRSIG expired; resign the zone.
- **Serial mismatch:** Serial not incremented before signing.

## Practical Use Cases

- **Public domains:** Protect against cache poisoning.
- **Corporate networks:** Internal DNSSEC for AD/LDAP.
- **Cloud services:** Route 53 and Cloudflare provide managed DNSSEC.

## Best Practices

1. Start with a subdomain to test.
2. Automate key rollover.
3. Monitor validation errors.
4. Document recovery procedures.

## Performance Considerations

- **Overhead:** signed responses are larger.
- **Latency:** Extra validation lookups.
- **CPU:** Cryptographic cost on authoritative servers.

## References

- [RFC 4033: DNS Security Introduction and Requirements](https://www.rfc-editor.org/rfc/rfc4033)
- [RFC 4034: Resource Records for the DNS Security Extensions](https://www.rfc-editor.org/rfc/rfc4034)
- [RFC 4035: Protocol Modifications for the DNS Security Extensions](https://www.rfc-editor.org/rfc/rfc4035)
- [RFC 5155: DNS Security (DNSSEC) Hashed Authenticated Denial of Existence](https://www.rfc-editor.org/rfc/rfc5155)
- [RFC 6781: DNSSEC Operational Practices, Version 2](https://www.rfc-editor.org/rfc/rfc6781)
- [RFC 8624: Algorithms DNSSEC](https://www.rfc-editor.org/rfc/rfc8624)
- [BIND 9: guide to DNSSEC](https://bind9.readthedocs.io/en/latest/dnssec-guide.html)
- [Self-hosted DNS: resolver and authoritative server](dns_selfhosted.md)
- [PTR Records and Reverse Zones](registros_ptr_zonas_inversas.md)
- [TLS Certificates](certificados_tls.md)
