---
title: "Your first Ansible playbook: two servers, one file and no surprises"
description: "An inventory, a playbook that installs Nginx and the test that matters: running it twice and the second run changing nothing."
updated: 2026-12-26
---

You set up a server by hand, write down the steps and two months later you build another one. You follow your notes and the result isn't the same, because there was something you did and didn't write down.

With Ansible, the notes are what gets executed. Let's see it with the minimum: two Debian machines and an Nginx with its own page.

## What you need

Ansible is installed only on your machine. The servers just need Python, and you need to be able to get in over SSH with a key and a user with `sudo`.

```bash
pipx install --include-deps ansible
```

## Who

The inventory says which machines there are and what the groups are called. Save it as `inventario.ini`:

```ini
[web]
web1.example.com
web2.example.com

[web:vars]
ansible_user=admin
```

Before going on, check that you can reach all of them:

```bash
ansible -i inventario.ini web -m ansible.builtin.ping
```

This is not the usual network ping: it logs in over SSH and checks that Python answers. If this fails, the problem is in the access and not in whatever you write next.

## What you want to be there

Create an `index.html` with whatever you like and, next to it, `web.yml`:

```yaml
---
- name: Web server
  hosts: web
  become: true
  tasks:
    - name: Nginx installed
      ansible.builtin.apt:
        name: nginx
        state: present
        update_cache: true

    - name: Home page
      ansible.builtin.copy:
        src: index.html
        dest: /var/www/html/index.html
        mode: "0644"

    - name: Nginx running and enabled after reboot
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true
```

Look at the task names. They don't say "install Nginx", they say "Nginx installed". You describe how the machine has to end up, and Ansible decides whether anything needs touching.

## Run it twice

First, a rehearsal that shows the changes without applying them:

```bash
ansible-playbook -i inventario.ini web.yml --check --diff -K
```

`-K` asks you for the `sudo` password. On a freshly installed machine, the rehearsal may complain about the Nginx service: that's normal, because since nothing has been installed, the service doesn't exist yet.

Now for real, removing `--check`. And then once more.

The second run is the one that counts. In the final summary, `changed` has to be 0. That means you can run the playbook tomorrow, or a year from now, without fear of breaking what already works. If a task changes something on every run, review it: it is usually a `shell` or a `command` that doesn't know whether its job is already done.

## Where it gets harder

With two servers and three tasks, one file is enough. Don't build a role structure on day one. It will come on its own when you copy the same block into a second playbook, and that is the moment to turn it into a role.

What you should do right from the start is passwords. As soon as you need one, encrypt it with `ansible-vault` before it ends up in Git.

The examples have not been tested end to end. Try them somewhere you can afford to break.

## Keep going

If you'd rather first see what it is for in a real case, there is [Ansible: what it is and what it's for](ansible_que_es.md). The reference is on the [Ansible page of the documentation](https://docs.frikiteam.es/en/doc/ansible/ansible_base/) and in the [official getting started guide](https://docs.ansible.com/projects/ansible/latest/getting_started/index.html).

The playbook passes the syntax check with ansible-core 2.22.1, but is untested against real servers.
