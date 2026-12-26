---
title: "Audits without the scramble: let your servers produce their own proof"
description: "A dated OpenSCAP scan, repeated every month and stored where nobody can touch it up."
updated: 2026-12-26
---

The auditor asks to see how production was configured in March. You did the work: hardened SSH, firewall, patches. What you do not have is anything from March, and logging in over SSH today to show it does not answer the question.

The way out is unheroic. An automatic process that, every so often, measures each machine against a named set of rules and stores the result with its date. For operating system configuration, [OpenSCAP](https://www.open-scap.org/) does that.

## What an audit really asks for

It helps to separate three things. There is the control, what the standard wants ("only those who should get in do"). There is the implementation, what you do to meet it. And there is the evidence, what you show to prove it has been happening. The third is usually the one missing.

Neither GDPR nor ISO 27001 ships a mandatory `sshd_config`, and there is no scan profile by those names. You pick a technical profile, such as the CIS or ANSSI ones, and explain which controls it covers. What the standard demands in your case is a matter for your legal advisers and your auditor, not for a tool.

## The first scan

On RHEL, Rocky or AlmaLinux 9:

```bash
sudo dnf install -y openscap-scanner scap-security-guide

DS=/usr/share/xml/scap/ssg/content/ssg-rhel9-ds.xml
oscap info "$DS"    # which profiles it brings
```

The content comes as one file per distribution. Using another one's gives a report full of non-applicable rules that looks scary and means nothing. On Debian and Ubuntu the packages and available profiles differ, so check `oscap info` before assuming there is a CIS one.

Now the scan, with the date in the name:

```bash
STAMP=$(date -u +%Y%m%dT%H%M%SZ)
sudo mkdir -p /var/evidence

sudo oscap xccdf eval \
  --profile xccdf_org.ssgproject.content_profile_cis \
  --results-arf /var/evidence/$(hostname)-$STAMP-arf.xml \
  --report      /var/evidence/$(hostname)-$STAMP.html \
  "$DS"
```

The HTML is for you to read and the ARF is what gets archived. Do not be alarmed if the command ends with exit code 2: it means some rule failed, which is normal the first time. Code 1 is a real execution error.

## Fixing without locking yourself out

`oscap` can correct things on the fly with `--remediate`. Do not do that on a machine that matters: it may harden SSH and leave you without access, or stop a service that was in use.

It is better to have it generate a playbook, read it and rehearse it:

```bash
oscap xccdf generate fix --fix-type ansible \
  --profile xccdf_org.ssgproject.content_profile_cis \
  --output remediate.yml "$DS"

ansible-playbook -i inventory.ini remediate.yml --check --diff
```

Apply in pieces, first on a disposable machine, and scan again afterwards. That second report is the proof that the fix worked.

There will be rules you cannot meet. Declare them as exceptions in a tailoring file, with the reason, who approved it and until when. An explained failure can be defended; forty failures without a line next to them cannot.

## Do not rely on your memory

If someone has to remember to run it, in the busiest month it will not run. Put it in a systemd timer or in your CI, once a month, and get the reports off the machine.

The destination matters as much as the scan. If whoever administers the server can rewrite the reports about that server, they are worth little. A bucket with [S3 Object Lock in compliance mode](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lock.html) prevents them being deleted or overwritten for the period you set, even by the root account. For that very reason, try a short period before setting years.

The commands here come from the documentation and have not been run against a real host.

## Next

Start now, even if the report looks ugly: history is the one thing you cannot manufacture later. The [full compliance page](https://docs.frikiteam.es/en/doc/cybersecurity/cumplimiento_auditoria/) covers GDPR on infrastructure, access auditing with auditd, log retention and the pre-audit checklist. For applying the controls themselves, [Linux hardening](hardening_linux.md).
