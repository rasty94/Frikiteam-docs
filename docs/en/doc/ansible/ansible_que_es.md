---
title: "Ansible: what it is and what it is for"
description: "What Ansible is and what it is for: deploying a server on OpenStack, logging in, installing Docker and leaving the service running without touching the console."
tags: ['ansible', 'automation', 'openstack', 'docker']
updated: 2026-12-28
difficulty: beginner
estimated_time: 3 min
category: DevOps
status: published
last_reviewed: 2026-12-26
prerequisites: ["None"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Ansible: what it is and what it is for

## What is Ansible?

Ansible is an *agentless* automation tool (nothing to install on the managed servers, it works over SSH or WinRM) for provisioning infrastructure, configuring systems and deploying applications in a repeatable way.

Its strengths for getting started quickly:

- **Open Source**, with no dependencies on the target nodes beyond SSH and Python.
- **Declarative and idempotent**: you describe the desired state in YAML and can run the same playbook several times without breaking what is already right.
- **A large ecosystem of collections and roles** maintained by the community and by vendors themselves.

## A practical example: deploying to the cloud without touching the console

Imagine we want to deploy a server on an OpenStack-based cloud (such as Oasix), log in, adjust the base system configuration, install Docker and start a service. Doing it by hand takes a good while, and it is easy to slip in silly mistakes that force you to repeat steps.

With Ansible, instead of starting from scratch, we can rely on ready-made collections:

- [The `openstack.cloud` collection](https://docs.ansible.com/projects/ansible/latest/collections/openstack/cloud/index.html) to create the instance, networks and security groups in OpenStack.
- [The `community.docker` collection](https://galaxy.ansible.com/ui/repo/published/community/docker/docs/) to manage containers or Compose stacks. Docker itself is installed like any other package, with `ansible.builtin.apt` or `ansible.builtin.dnf`.

![The steps of deploying a server by hand, with an arrow going back when the service doesn't work](despliegue-manual-vs-ansible.png)

## Where to go next

To go from the idea to your first inventories, playbooks and roles, continue with [Ansible: infrastructure automation](ansible_base.md). To test your roles before running them, see [Roles and testing with Molecule](roles_testing.md).

## References

- [The `openstack.cloud` collection](https://docs.ansible.com/projects/ansible/latest/collections/openstack/cloud/index.html)
- [The `community.docker` collection](https://docs.ansible.com/projects/ansible/latest/collections/community/docker/index.html)
