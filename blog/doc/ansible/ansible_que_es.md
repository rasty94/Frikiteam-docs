---
title: "Ansible: qué es y para qué sirve"
description: "Qué es Ansible y para qué sirve, con un ejemplo completo: crear un servidor en OpenStack, instalar Docker y dejar un servicio en marcha con un solo comando."
updated: 2026-12-28
---

Creas un servidor en la nube, entras por SSH, ajustas cuatro cosas, instalas Docker, levantas el servicio y lo pruebas. Si algo falla, vuelves atrás y repites pasos. El diagrama de hacerlo a mano es este, y la flecha de la derecha es donde se va la tarde:

![Los pasos de desplegar un servidor a mano, con una flecha que vuelve atrás cuando el servicio no funciona](despliegue-manual-vs-ansible.png)

Ansible sirve para escribir esos pasos en un fichero y que los ejecute él, en un servidor o en cincuenta.

## Qué es, en tres ideas

**No instala nada en los servidores.** Lo lanzas desde tu equipo y entra por SSH, igual que tú. En el otro lado basta con que haya Python. También maneja Windows, por WinRM.

**Describes el resultado, no las órdenes.** En vez de «ejecuta `apt install`», escribes «este paquete tiene que estar». Si ya está, no toca nada. Por eso puedes lanzar el mismo fichero cien veces, y a eso se le llama ser idempotente.

**Casi todo está hecho.** Hay colecciones de módulos para nubes, contenedores, cabinas de disco y equipos de red, muchas mantenidas por sus fabricantes. Tú las combinas.

Al fichero se le llama *playbook* y se escribe en YAML.

## El diagrama, convertido en un fichero

Este playbook recorre los pasos de arriba. Usa dos colecciones: [`openstack.cloud`](https://docs.ansible.com/projects/ansible/latest/collections/openstack/cloud/index.html), que crea la máquina, y [`community.docker`](https://docs.ansible.com/projects/ansible/latest/collections/community/docker/index.html), que maneja los contenedores. Las dos vienen con el paquete `ansible`; para la primera hace falta además `openstacksdk` en tu equipo.

```yaml
---
- name: Crear el servidor
  hosts: localhost
  gather_facts: false
  tasks:
    - name: Instancia en OpenStack
      openstack.cloud.server:
        cloud: mi-nube
        name: web1
        image: debian-13
        flavor: m1.small
        key_name: mi-clave
        network: publica
        security_groups: [web]
      register: vm

    - name: Añadirlo al inventario de esta ejecución
      ansible.builtin.add_host:
        name: web1
        groups: nuevos
        ansible_host: "{{ vm.server.addresses['publica'][0].addr }}"
        ansible_user: debian

- name: Instalar Docker y levantar el servicio
  hosts: nuevos
  become: true
  gather_facts: false
  tasks:
    - name: Esperar a que se pueda entrar
      ansible.builtin.wait_for_connection:
        timeout: 300

    - name: Docker y Compose
      ansible.builtin.apt:
        name: [docker.io, docker-cli, docker-compose]
        update_cache: true

    - name: Docker en marcha, también tras un reinicio
      ansible.builtin.service:
        name: docker
        state: started
        enabled: true

    - name: Directorio del servicio
      ansible.builtin.file:
        path: /opt/web
        state: directory
        mode: "0755"

    - name: Fichero de Compose
      ansible.builtin.copy:
        src: compose.yml
        dest: /opt/web/compose.yml
        mode: "0644"

    - name: Servicio en marcha
      community.docker.docker_compose_v2:
        project_src: /opt/web
```

La primera parte se ejecuta en tu equipo y habla con la API de la nube. `mi-nube` es el nombre que le hayas dado en tu `clouds.yaml`, y la red, la imagen y el tamaño son los de tu proveedor. Después apunta la IP de la máquina nueva y la segunda parte entra en ella.

Al lado va el `compose.yml` del servicio, el mismo que usarías a mano. Y se lanza así:

```bash
ansible-playbook desplegar.yml
```

La segunda parte la he ejecutado dos veces seguidas sobre un Debian 13 recién creado, con Ansible 2.22.1. La primera instala Docker y deja el servicio contestando. La segunda termina con `changed=0`: todo estaba ya como decía el fichero. La creación en OpenStack solo ha pasado la comprobación de sintaxis, porque depende de cada nube.

## Cuándo merece la pena

Para un servidor que montas una vez y no vas a repetir, escribir el playbook lleva más que hacerlo a mano. Compensa a partir del segundo, o cuando quieres poder rehacer el primero dentro de un año sin acordarte de nada.

Tampoco es la mejor herramienta para crear mucha infraestructura en la nube. Ansible sabe crear la máquina, pero no lleva la cuenta de lo que creó: si borras esa tarea del fichero, el servidor sigue ahí y se sigue pagando. Para eso es más cómodo Terraform u OpenTofu, y dejar a Ansible lo que pasa dentro.

## Para seguir

Para escribir el tuyo desde cero, con dos servidores y sin nube, [tu primer playbook de Ansible](ansible_base.md). Si lo que te suena raro es la parte de los contenedores, [Docker: qué es](../docker/docker_que_es.md). La [página de la documentación](https://docs.frikiteam.es/doc/ansible/ansible_que_es/) resume lo básico.
