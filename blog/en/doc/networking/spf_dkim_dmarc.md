---
title: "Stop others sending mail as your domain: SPF, DKIM and DMARC in order"
description: "Anyone can type your address as the sender. Three DNS records so the receiver can tell, and how to tighten them without losing your own mail."
updated: 2026-12-26
---

A reply arrives to an email you never wrote. Someone is sending messages with your domain as the sender, and they did not need to break into your server to do it: email lets you put whatever you like there.

What you can do is publish in your DNS how to recognise legitimate mail. There are three pieces, and the order in which you add them matters.

## SPF: where you send from

A TXT record at the root of the domain listing the authorised servers. If you send with Google Workspace:

```bind
example.com.  IN TXT "v=spf1 include:_spf.google.com -all"
```

Before writing it, take stock. The website that sends the contact form, the newsletter service, the printer that emails scans: whatever is missing will fail. Each provider tells you which `include` to add. There can be only one SPF record per domain, so everything goes on the same line. End it with `~all` (suspicious) while in doubt, and with `-all` (reject) once you are sure of the list.

## DKIM: the message is signed

The sending server signs each message with a private key and you publish the public one at `selector._domainkey.example.com`. In Google Workspace or Microsoft 365 the key is generated from their panel and you only have to copy the record and turn signing on. On your own Postfix the usual choice is OpenDKIM:

```bash
opendkim-genkey -s selector -d example.com
```

It leaves you `selector.private`, which never leaves the server, and `selector.txt`, with the DNS record. Once it is published and OpenDKIM is configured, check it:

```bash
opendkim-testkey -d example.com -s selector -vvv
```

## DMARC: what to do when something fails

SPF and DKIM on their own do not look at the sender the person sees. DMARC does: it requires the `From:` domain to match the one that passed SPF or DKIM, and says what to do if it does not. Start without punishing anyone, just asking for reports:

```bind
_dmarc.example.com.  IN TXT "v=DMARC1; p=none; rua=mailto:dmarc@example.com"
```

For a few weeks you will receive XML summaries with the IPs sending in your name and whether they pass or fail. This is where the service you forgot in your inventory shows up. When everything of yours passes, move to `p=quarantine` and later to `p=reject`.

If you follow an old guide, you will see it suggests ramping up by percentages with `pct=`. The current version of the standard, [RFC 9989](https://www.rfc-editor.org/rfc/rfc9989), has removed it. In its place there is `t=y`, which asks the receiver to apply one step less than the published policy while you test.

Careful if you use mailing lists: they resend your messages modified, the signature may stop being valid, and with `p=reject` some will end up rejected.

## Not optional if you want to be delivered

[Gmail requires SPF or DKIM from every sender](https://support.google.com/a/answer/81126), and asks anyone sending more than 5,000 messages a day for SPF, DKIM and DMARC, even with `p=none`. You also need the IP to have [reverse DNS](registros_ptr_zonas_inversas.md).

Check what is published from outside:

```bash
dig +short TXT example.com
dig +short TXT selector._domainkey.example.com
dig +short TXT _dmarc.example.com
```

And send a message to an external mailbox to read the `spf`, `dkim` and `dmarc` results in its headers.

The records and commands here are untested against a real domain. And keep the limit in mind: this protects your exact domain, it does not stop someone registering a similar one.

## Where to go next

To stop those records being tampered with on the way there is [DNSSEC](dnssec.md). The full syntax, all the tags and a script to read the reports are on the [full SPF, DKIM and DMARC page](https://docs.frikiteam.es/en/doc/networking/spf_dkim_dmarc/).
