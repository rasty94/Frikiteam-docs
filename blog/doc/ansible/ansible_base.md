---
title: "Tu primer playbook de Ansible: dos servidores, un fichero y ninguna sorpresa"
description: "Un inventario, un playbook que instala Nginx y la prueba que importa: lanzarlo dos veces y que la segunda no cambie nada."
updated: 2026-12-26
---

Instalas un servidor a mano, apuntas los pasos y dos meses después montas otro. Sigues tus notas y el resultado no es el mismo, porque hubo algo que hiciste y no apuntaste.

Con Ansible las notas son lo que se ejecuta. Vamos a verlo con lo mínimo: dos máquinas Debian y un Nginx con una página propia.

## Qué necesitas

Ansible se instala solo en tu equipo. En los servidores basta con que haya Python y puedas entrar por SSH con una clave y un usuario con `sudo`.

```bash
pipx install --include-deps ansible
```

## A quién

El inventario dice qué máquinas hay y cómo se llaman los grupos. Guárdalo como `inventario.ini`:

```ini
[web]
web1.example.com
web2.example.com

[web:vars]
ansible_user=admin
```

Antes de seguir, comprueba que llegas a todas:

```bash
ansible -i inventario.ini web -m ansible.builtin.ping
```

No es el ping de red de siempre: entra por SSH y comprueba que Python responde. Si esto falla, el problema está en el acceso y no en lo que escribas después.

## Qué quieres que haya

Crea un `index.html` con lo que quieras y, al lado, `web.yml`:

```yaml
---
- name: Servidor web
  hosts: web
  become: true
  tasks:
    - name: Nginx instalado
      ansible.builtin.apt:
        name: nginx
        state: present
        update_cache: true

    - name: Página de inicio
      ansible.builtin.copy:
        src: index.html
        dest: /var/www/html/index.html
        mode: "0644"

    - name: Nginx arrancado y activo tras reiniciar
      ansible.builtin.service:
        name: nginx
        state: started
        enabled: true
```

Fíjate en los nombres de las tareas. No dicen «instalar Nginx», dicen «Nginx instalado». Describes cómo tiene que quedar la máquina, y Ansible decide si hace falta tocar algo.

## Lánzalo dos veces

Primero, un ensayo que enseña los cambios sin aplicarlos:

```bash
ansible-playbook -i inventario.ini web.yml --check --diff -K
```

`-K` te pide la contraseña de `sudo`. En una máquina recién instalada, el ensayo puede quejarse del servicio de Nginx: es normal, porque como no ha instalado nada, el servicio todavía no existe.

Ahora de verdad, quitando `--check`. Y luego otra vez.

La segunda pasada es la que cuenta. En el resumen final, `changed` tiene que ser 0. Eso quiere decir que puedes lanzar el playbook mañana, o dentro de un año, sin miedo a romper lo que ya funciona. Si una tarea cambia algo en cada pasada, revísala: suele ser un `shell` o un `command` que no sabe si su trabajo ya está hecho.

## Dónde se complica

Con dos servidores y tres tareas, un fichero basta. No montes una estructura de roles el primer día. Llegará sola cuando copies el mismo bloque en un segundo playbook, y ese es el momento de convertirlo en un rol.

Lo que sí conviene hacer bien desde el principio son las contraseñas. En cuanto necesites una, cífrala con `ansible-vault` antes de que acabe en Git.

Los ejemplos no están probados de principio a fin. Ensáyalos donde puedas romper algo.

## Para seguir

Si prefieres ver primero para qué sirve en un caso real, está [Ansible: qué es y para qué sirve](ansible_que_es.md). La referencia está en la [página de Ansible de la documentación](https://docs.frikiteam.es/doc/ansible/ansible_base/) y en la [guía oficial de introducción](https://docs.ansible.com/projects/ansible/latest/getting_started/index.html).

El playbook pasa la comprobación de sintaxis con ansible-core 2.22.1; falta probarlo contra servidores reales.
