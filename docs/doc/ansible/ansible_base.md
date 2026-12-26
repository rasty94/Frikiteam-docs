---
title: "Ansible - Automatización de Infraestructura"
description: "Automatización de infraestructura con Ansible: inventarios, playbooks, roles, Ansible Vault y buenas prácticas en producción."
tags: ['ansible', 'automation', 'secrets', 'best-practices']
updated: 2026-12-26
difficulty: beginner
estimated_time: 2 min
category: DevOps
status: published
last_reviewed: 2026-12-26
prerequisites: ["SSH y Linux básico"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Ansible - Automatización de Infraestructura

## Introducción a Ansible

Ansible es una herramienta de automatización de TI que puede configurar sistemas, desplegar software y orquestar tareas. No requiere instalar agentes en los nodos gestionados: se conecta por SSH y necesita Python en el destino.

## Iniciar con Ansible en 15 minutos

El [tutorial oficial de introducción](https://docs.ansible.com/projects/ansible/latest/getting_started/index.html) te lleva hasta el primer playbook.

## Características principales

- **Sin agentes**: no requiere software especial en los nodos gestionados
- **YAML**: las tareas se describen en ficheros de texto
- **SSH**: es el transporte por defecto
- **Idempotencia**: los módulos solo cambian lo que no está ya en el estado pedido; `command` y `shell` no lo garantizan

## Componentes básicos

### Inventario

El inventario define los hosts y grupos de hosts que Ansible gestionará. Puede escribirse en formato INI o YAML; este es INI:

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

Los playbooks son archivos YAML que describen las tareas a ejecutar.

```yaml
# playbook.yml
---
- name: Configurar servidor web
  hosts: webservers
  become: true
  tasks:
    - name: Instalar Apache
      ansible.builtin.apt:
        name: apache2
        state: present
        update_cache: true
```

Se ejecuta con `ansible-playbook -i inventory.ini playbook.yml`.

### Roles

Los roles permiten organizar playbooks y otros archivos de manera modular. En [Roles y testing con Molecule](roles_testing.md) se explica cómo crearlos y probarlos.

## Casos de uso comunes

- Configuración de servidores
- Despliegue de aplicaciones
- Gestión de configuraciones
- Automatización de tareas repetitivas

!!! tip "¿Buscas comandos rápidos?"
    Consulta nuestras **[Recetas rápidas](../recipes.md#ansible)** para comandos copy-paste comunes.

!!! warning "¿Problemas con Ansible?"
    Revisa nuestra **[sección de troubleshooting](../../troubleshooting.md)** para soluciones a errores comunes.

## Referencias

- [Introducción oficial a Ansible](https://docs.ansible.com/projects/ansible/latest/getting_started/index.html)
- [Documentación de Ansible](https://docs.ansible.com/)
- [Código fuente en GitHub](https://github.com/ansible/ansible)
- [Ansible Galaxy (roles y colecciones)](https://galaxy.ansible.com/)
- [Comunidad en Reddit: r/ansible](https://www.reddit.com/r/ansible/)
