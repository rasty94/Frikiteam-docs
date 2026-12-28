---
title: "Ansible: what it is and what it is for"
description: "What Ansible is and what it is for, with a full example: create a server on OpenStack, install Docker and leave a service running with a single command."
updated: 2026-12-28
---

You create a server in the cloud, log in over SSH, adjust a few things, install Docker, start the service and test it. If something fails, you go back and repeat steps. This is the diagram of doing it by hand (in Spanish), and the arrow on the right is where the afternoon goes:

![The steps of deploying a server by hand, with an arrow going back when the service doesn't work](despliegue-manual-vs-ansible.png)

Ansible lets you write those steps in a file and have it run them, on one server or on fifty.

## What it is, in three ideas

**It installs nothing on the servers.** You run it from your computer and it logs in over SSH, just like you do. The other side only needs Python. It also manages Windows, over WinRM.

**You describe the result, not the commands.** Instead of "run `apt install`", you write "this package has to be there". If it already is, nothing changes. That's why you can run the same file a hundred times, and it's what people mean by idempotent.

**Most of it is already done.** There are module collections for clouds, containers, storage arrays and network gear, many of them maintained by the vendors. You combine them.

The file is called a *playbook* and it's written in YAML.

## The diagram, turned into a file

This playbook goes through the steps above. It uses two collections: [`openstack.cloud`](https://docs.ansible.com/projects/ansible/latest/collections/openstack/cloud/index.html), which creates the machine, and [`community.docker`](https://docs.ansible.com/projects/ansible/latest/collections/community/docker/index.html), which handles the containers. Both come with the `ansible` package; the first one also needs `openstacksdk` on your computer.

```yaml
---
- name: Create the server
  hosts: localhost
  gather_facts: false
  tasks:
    - name: OpenStack instance
      openstack.cloud.server:
        cloud: my-cloud
        name: web1
        image: debian-13
        flavor: m1.small
        key_name: my-key
        network: public
        security_groups: [web]
      register: vm

    - name: Add it to this run's inventory
      ansible.builtin.add_host:
        name: web1
        groups: new_servers
        ansible_host: "{{ vm.server.addresses['public'][0].addr }}"
        ansible_user: debian

- name: Install Docker and start the service
  hosts: new_servers
  become: true
  gather_facts: false
  tasks:
    - name: Wait until we can log in
      ansible.builtin.wait_for_connection:
        timeout: 300

    - name: Docker and Compose
      ansible.builtin.apt:
        name: [docker.io, docker-cli, docker-compose]
        update_cache: true

    - name: Docker running, also after a reboot
      ansible.builtin.service:
        name: docker
        state: started
        enabled: true

    - name: Service directory
      ansible.builtin.file:
        path: /opt/web
        state: directory
        mode: "0755"

    - name: Compose file
      ansible.builtin.copy:
        src: compose.yml
        dest: /opt/web/compose.yml
        mode: "0644"

    - name: Service running
      community.docker.docker_compose_v2:
        project_src: /opt/web
```

The first part runs on your computer and talks to the cloud's API. `my-cloud` is whatever name you gave it in your `clouds.yaml`, and the network, image and size are your provider's. Then it notes the new machine's IP and the second part logs into it.

Next to it goes the service's `compose.yml`, the same one you would use by hand. And you run it like this:

```bash
ansible-playbook deploy.yml
```

I ran the second part twice in a row on a freshly created Debian 13, with Ansible 2.22.1. The first run installs Docker and leaves the service answering. The second ends with `changed=0`: everything already matched the file. The OpenStack part has only been through the syntax check, because it depends on each cloud.

## When it's worth it

For a server you set up once and won't repeat, writing the playbook takes longer than doing it by hand. It pays off from the second one on, or when you want to be able to rebuild the first a year from now without remembering anything.

It isn't the best tool for creating a lot of cloud infrastructure either. Ansible can create the machine, but it doesn't keep track of what it created: if you delete that task from the file, the server is still there and still being billed. Terraform or OpenTofu are more comfortable for that, leaving Ansible in charge of what happens inside.

## Where to go next

To write your own from scratch, with two servers and no cloud, [your first Ansible playbook](ansible_base.md). If the containers are the unfamiliar part, [Docker: what it is](../docker/docker_que_es.md). The [documentation page](https://docs.frikiteam.es/en/doc/ansible/ansible_que_es/) sums up the basics.
