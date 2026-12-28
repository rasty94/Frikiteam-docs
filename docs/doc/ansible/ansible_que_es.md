---
title: "Ansible: qué es y para qué sirve"
description: "Qué es Ansible y para qué sirve: desplegar un servidor en OpenStack, entrar en él, instalar Docker y dejar el servicio corriendo sin tocar la consola."
tags: ['ansible', 'automation', 'openstack', 'docker']
updated: 2026-12-28
difficulty: beginner
estimated_time: 3 min
category: DevOps
status: published
last_reviewed: 2026-12-26
prerequisites: ["Ninguno"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Ansible: qué es y para qué sirve

## ¿Qué es Ansible?

Ansible es una herramienta de automatización *agentless* (no requiere instalar ningún agente en los servidores gestionados, trabaja sobre SSH o WinRM) que sirve para aprovisionar infraestructura, configurar sistemas y desplegar aplicaciones de forma repetible.

Sus puntos fuertes para empezar rápido:

- **Open Source** y sin dependencias en los nodos destino más allá de SSH y Python.
- **Declarativo e idempotente**: describes el estado deseado en YAML y puedes lanzar el mismo playbook varias veces sin romper lo que ya está bien.
- **Gran ecosistema de colecciones y roles** mantenidos por la comunidad y los propios fabricantes.

## Un ejemplo práctico: desplegar en la nube sin tocar la consola

Imaginad que queremos desplegar un servidor en una nube basada en OpenStack (como Oasix), entrar en él, ajustar la configuración base del sistema, instalar Docker y levantar un servicio. Hacerlo a mano lleva un buen rato y es fácil colar errores tontos que obligan a repetir pasos.

Con Ansible, en lugar de empezar desde cero, podemos apoyarnos en colecciones ya hechas:

- [Colección `openstack.cloud`](https://docs.ansible.com/projects/ansible/latest/collections/openstack/cloud/index.html) para crear la instancia, redes y grupos de seguridad en OpenStack.
- [Colección `community.docker`](https://galaxy.ansible.com/ui/repo/published/community/docker/docs/) para gestionar contenedores o stacks Compose. Docker en sí se instala como cualquier otro paquete, con `ansible.builtin.apt` o `ansible.builtin.dnf`.

![Los pasos de desplegar un servidor a mano, con una flecha que vuelve atrás cuando el servicio no funciona](despliegue-manual-vs-ansible.png)

## Por dónde seguir

Si quieres pasar de la idea a tus primeros inventarios, playbooks y roles, sigue con [Ansible: automatización de infraestructura](ansible_base.md). Para probar los roles antes de lanzarlos, [Roles y testing con Molecule](roles_testing.md).

## Referencias

- [Colección `openstack.cloud`](https://docs.ansible.com/projects/ansible/latest/collections/openstack/cloud/index.html)
- [Colección `community.docker`](https://docs.ansible.com/projects/ansible/latest/collections/community/docker/index.html)
