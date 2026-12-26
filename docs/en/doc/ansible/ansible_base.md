---
title: "Ansible - Infrastructure Automation"
description: "Infrastructure automation with Ansible: inventories, playbooks, roles, Ansible Vault, and production best practices."
tags: ['ansible', 'automation', 'secrets', 'best-practices']
category: DevOps
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: beginner
status: published
estimated_time: 2 min
prerequisites: ["Basic SSH and Linux"]
---

# Ansible - Infrastructure Automation

## Introduction to Ansible

Ansible is an IT automation tool that can configure systems, deploy software and orchestrate tasks. It doesn't require installing agents on managed nodes: it connects over SSH and needs Python on the target.

## Start with Ansible in 15 minutes

The [official getting started tutorial](https://docs.ansible.com/projects/ansible/latest/getting_started/index.html) takes you to your first playbook.

## Key features

- **Agentless**: no special software required on managed nodes
- **YAML**: tasks are described in text files
- **SSH**: it is the default transport
- **Idempotency**: modules only change what isn't already in the requested state; `command` and `shell` don't guarantee it

## Basic components

### Inventory

The inventory defines the hosts and host groups that Ansible will manage. It can be written in INI or YAML format; this one is INI:

```ini
# inventory.ini
[webservers]
web1.example.com
web2.example.com

[dbservers]
db1.example.com
db2.example.com
```

### Playbooks

Playbooks are YAML files that describe the tasks to be executed.

```yaml
# playbook.yml
---
- name: Configure web server
  hosts: webservers
  become: true
  tasks:
    - name: Install Apache
      ansible.builtin.apt:
        name: apache2
        state: present
        update_cache: true
```

Run it with `ansible-playbook -i inventory.ini playbook.yml`.

### Roles

Roles allow organizing playbooks and other files in a modular way. [Roles and testing with Molecule](roles_testing.md) explains how to create and test them.

## Common use cases

- Server configuration
- Application deployment
- Configuration management
- Automation of repetitive tasks

!!! tip "Looking for quick commands?"
    Check our **[Quick recipes](../recipes.md#ansible)** for common copy-paste commands.

!!! warning "Trouble with Ansible?"
    See our **[troubleshooting section](../../troubleshooting.md)** for solutions to common errors.

## References

- [Official Ansible getting started guide](https://docs.ansible.com/projects/ansible/latest/getting_started/index.html)
- [Ansible documentation](https://docs.ansible.com/)
- [Source code on GitHub](https://github.com/ansible/ansible)
- [Ansible Galaxy (roles and collections)](https://galaxy.ansible.com/)
- [Community on Reddit: r/ansible](https://www.reddit.com/r/ansible/)
