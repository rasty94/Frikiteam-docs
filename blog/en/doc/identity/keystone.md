---
title: "A 401 in OpenStack: four commands before you change the password"
description: "How to tell apart, in Keystone, a credentials problem from a domain, role or wrong-endpoint one, without reading logs at random."
updated: 2026-12-26
---

`openstack server list` answers `401`. You change the password and nothing changes. You go to the Nova logs and find nothing, because the request may never have arrived.

Keystone does two things: it checks who you are and gives you a token, and it also publishes the catalog, the list of URLs where each service lives. A failure in either looks like "I can't get in". These four steps separate the cases.

## 1. Can I get a token?

```bash
openstack token issue
```

If it fails, the problem is in what you send. Before the password, look at the domains. In Keystone, users and projects live inside a domain, and they can be in different ones. That is why there are two variables:

```bash
env | grep ^OS_ | grep -v PASSWORD
```

`OS_USER_DOMAIN_NAME` is your user's domain and `OS_PROJECT_DOMAIN_NAME` is the project's. Setting them equal out of habit works until they aren't. If you use `clouds.yaml` they are `user_domain_name` and `project_domain_name`.

## 2. Is the catalog telling the truth?

```bash
openstack catalog list
```

With a valid token, the client takes each service's URL from here. You can have a perfect `OS_AUTH_URL` and still fail against Nova because its endpoint is registered wrong. Look for addresses that no longer exist or a private IP on the `public` interface.

Services talk to each other over the `internal` interface. If Glance's points somewhere dead, what you see is an instance stuck in `BUILD` that ends in `ERROR`, and nothing pointing at Glance.

To fix it, change the endpoint with the client:

```bash
openstack endpoint list --service glance --interface internal
openstack endpoint set --url https://10.0.20.100:9292 <ENDPOINT_ID>
```

If you deploy with Kolla-Ansible, fix it in `globals.yml`, because the next reconfigure will overwrite a change made by hand.

## 3. Do I have the role, and in the right place?

A `403` with valid credentials is usually this.

```bash
openstack role assignment list --names --user alice
openstack role assignment list --names --project acme-prod
```

Look at both. A role that arrives through a group shows up with the user column empty, so searching by user alone you won't see it. And the token is valid for a specific scope: being `admin` on one project does not make you `admin` on another.

If you have just removed a role and the user can still act, wait a few minutes. Each service caches the tokens it has already validated, [300 seconds by default](https://docs.openstack.org/keystonemiddleware/latest/middlewarearchitecture.html).

## 4. Which URL is failing?

```bash
openstack --debug server list
```

It shows the HTTP requests, with the real URL being used. It is noisy, but the answer is there when everything above looks right. Review that output before pasting it into a ticket.

If the first step works and this one fails, suspect the catalog, the network or the target service before your credentials.

## When it only fails sometimes

A `401` on one call out of three, with several controllers, points to the Fernet keys. They encrypt the tokens and have to be identical on every node:

```bash
sudo md5sum /etc/keystone/fernet-keys/*
```

Compare the output from each node. The safe way to [rotate them](https://docs.openstack.org/keystone/latest/admin/fernet-token-faq.html) is to do it on a single one and copy the repository to the others. If your deployment tool manages them, let it.

If everyone loses their session at once, check whether keys are being rotated faster than tokens expire: a key that was still needed gets discarded.

## One thing I would do today

If you have a pipeline using a person's password, replace it with an application credential. You can revoke it without touching the account, limit its roles and give it an expiry date:

```bash
openstack application credential create ci-deploy \
  --role member --expiration 2027-12-31T00:00:00
```

The secret is shown only once.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Where to go next

Domains, policies, federation and high availability are on the [full documentation page](https://docs.frikiteam.es/en/doc/identity/keystone/). If OpenStack still sounds like alphabet soup, start with the [platform guide](../openstack/openstack_base.md).
