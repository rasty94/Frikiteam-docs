---
title: "Your Ansible role worked once: how to know it works the second time"
description: "A small role, a clean container and Molecule: apply, apply again and check the service answers, before a real server finds out for you."
updated: 2027-01-02
---

You run the playbook against the new machine, everything comes out green and the website answers. You call the role done. Three weeks later you apply it to another server and it fails, because it assumed a package that the first machine already had.

What you had checked is that the role worked once, on that machine, starting from that state. To know more you need a clean machine every time, two runs of the role and a look at the result. Molecule runs exactly that cycle with a container it creates and destroys itself.

## A role that fits in your head

Let's use an Nginx and a home page. In `roles/web/tasks/main.yml`:

```yaml
---
- name: Nginx installed
  ansible.builtin.apt:
    name: nginx
    state: present
    update_cache: true
    cache_valid_time: 3600

- name: Home page
  ansible.builtin.copy:
    content: "{{ web_saludo }}\n"
    dest: /var/www/html/index.html
    mode: "0644"

- name: Nginx started
  ansible.builtin.service:
    name: nginx
    state: started
```

And in `roles/web/defaults/main.yml`, the value that can be changed from outside:

```yaml
web_saludo: Hola
```

Put it in `defaults/`, not in `vars/`. Whatever lives in `vars/` overrides almost everything, and whoever uses your role will think their configuration is being ignored. They will be right.

## The test scenario

You need Docker running and, inside a Python virtual environment:

```bash
pip install ansible molecule "molecule-plugins[docker]" ansible-lint
```

A scenario is three files inside `roles/web/molecule/default/`. The first one, `molecule.yml`, says where to test:

```yaml
---
driver:
  name: docker
platforms:
  - name: debian13
    image: geerlingguy/docker-debian13-ansible:latest
    pre_build_image: true
    # Without systemd inside, the task that starts Nginx fails
    command: ""
    privileged: true
    cgroupns_mode: host
    volumes:
      - /sys/fs/cgroup:/sys/fs/cgroup:rw
provisioner:
  name: ansible
  env:
    ANSIBLE_ROLES_PATH: ${MOLECULE_PROJECT_DIRECTORY}/..
```

The `provisioner` block is easy to forget. Without it, on Molecule 26.12.0 the next file fails saying it cannot find the role. That file is `converge.yml`, an ordinary playbook that applies it:

```yaml
---
- name: Converge
  hosts: all
  tasks:
    - name: Apply the role
      ansible.builtin.include_role:
        name: web
```

The third one, `verify.yml`, checks what you actually care about:

```yaml
---
- name: Verify
  hosts: all
  tasks:
    - name: The page answers
      ansible.builtin.uri:
        url: http://localhost/
        return_content: true
      register: pagina

    - name: It says what it should
      ansible.builtin.assert:
        that: "'Hola' in pagina.content"
```

Note that it does not look for a certain line in a certain file. If tomorrow you change the template and the site still answers, the test has to keep passing.

The files pass `ansible-lint` 26.11.1.

## Run it

From `roles/web`:

```bash
molecule test
```

It creates the container, applies the role, applies it again, runs the checks and destroys everything. The second run is the idempotence test: if any task says `changed`, Molecule marks it as failed.

The usual culprits are `command` and `shell`, because Ansible cannot know what they did. If the command produces a file, name it with `creates`. If it only queries, `changed_when: false`. Another classic is a template that includes the date, which will differ on every run.

While you are writing the role, don't use `molecule test`, which deletes the container right when you want to look inside. Use `molecule converge` to apply, `molecule login` to get in and `molecule destroy` when you finish.

## What the container won't tell you

A container works for packages, files, templates and users, which is a good part of what a role does. It does not have your kernel and, although systemd does start here (at the price of a privileged container), it does not behave like the one on a server. If your role touches nftables, mounts disks or depends heavily on systemd units, test it on a virtual machine, because a green run in a container would give you false peace of mind.

Don't build a matrix of six distributions just in case, either. Test the ones you claim to support. And a role that only installs a package needs no scenario: `ansible-lint` is enough.

## Where to go next

Once this works on your machine, put it in CI so it runs on every change. The GitHub Actions workflow, the scenario matrix and verification with Testinfra are on the [full documentation page](https://docs.frikiteam.es/en/doc/ansible/roles_testing/). If you haven't written your first playbook yet, start with [the one with two servers and one file](ansible_base.md).
