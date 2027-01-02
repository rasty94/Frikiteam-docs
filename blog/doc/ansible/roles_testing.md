---
title: "Tu rol de Ansible funcionó una vez: cómo saber si funciona la segunda"
description: "Un rol pequeño, un contenedor limpio y Molecule: aplicar, volver a aplicar y comprobar que el servicio responde, antes de que lo descubra un servidor de verdad."
updated: 2027-01-02
---

Lanzas el playbook contra la máquina nueva, sale todo en verde y la web responde. Das el rol por bueno. Tres semanas después lo aplicas en otro servidor y falla porque daba por instalado un paquete que en la primera máquina ya estaba de antes.

Lo que habías comprobado es que el rol funcionaba una vez, en esa máquina y partiendo de ese estado. Para saber algo más necesitas una máquina limpia cada vez, aplicar el rol dos veces y mirar el resultado. Molecule hace justo ese ciclo con un contenedor que crea y destruye él.

## Un rol que quepa en la cabeza

Vamos con un Nginx y una página de inicio. En `roles/web/tasks/main.yml`:

```yaml
---
- name: Nginx instalado
  ansible.builtin.apt:
    name: nginx
    state: present
    update_cache: true
    cache_valid_time: 3600

- name: Página de inicio
  ansible.builtin.copy:
    content: "{{ web_saludo }}\n"
    dest: /var/www/html/index.html
    mode: "0644"

- name: Nginx arrancado
  ansible.builtin.service:
    name: nginx
    state: started
```

Y en `roles/web/defaults/main.yml`, el valor que se puede cambiar desde fuera:

```yaml
web_saludo: Hola
```

Ponlo en `defaults/` y no en `vars/`. Lo que está en `vars/` pisa casi todo, y quien use tu rol creerá que su configuración se ignora. Tendrá razón.

## El escenario de prueba

Necesitas Docker funcionando y, en un entorno virtual de Python:

```bash
pip install ansible molecule "molecule-plugins[docker]" ansible-lint
```

Un escenario son tres ficheros dentro de `roles/web/molecule/default/`. El primero, `molecule.yml`, dice dónde probar:

```yaml
---
driver:
  name: docker
platforms:
  - name: debian13
    image: geerlingguy/docker-debian13-ansible:latest
    pre_build_image: true
    # Sin systemd dentro, la tarea que arranca Nginx falla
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

El bloque `provisioner` es fácil de olvidar. Sin él, con Molecule 26.12.0 el siguiente fichero falla diciendo que no encuentra el rol. Ese es `converge.yml`, un playbook normal que lo aplica:

```yaml
---
- name: Converge
  hosts: all
  tasks:
    - name: Aplicar el rol
      ansible.builtin.include_role:
        name: web
```

El tercero, `verify.yml`, comprueba lo que de verdad te importa:

```yaml
---
- name: Verify
  hosts: all
  tasks:
    - name: La página responde
      ansible.builtin.uri:
        url: http://localhost/
        return_content: true
      register: pagina

    - name: Dice lo que tiene que decir
      ansible.builtin.assert:
        that: "'Hola' in pagina.content"
```

Fíjate en que no mira si existe tal línea en tal fichero. Si mañana cambias la plantilla y la web sigue respondiendo, la prueba tiene que seguir pasando.

Los ficheros pasan `ansible-lint` 26.11.1.

## Lanzarlo

Desde `roles/web`:

```bash
molecule test
```

Crea el contenedor, aplica el rol, lo vuelve a aplicar, ejecuta las comprobaciones y lo destruye todo. La segunda pasada es la prueba de idempotencia: si alguna tarea dice `changed`, Molecule la da por fallida.

Los culpables habituales son `command` y `shell`, porque Ansible no puede saber qué han hecho. Si el comando genera un fichero, dile cuál con `creates`. Si solo consulta, `changed_when: false`. Otro clásico es una plantilla que incluye la fecha, que será distinta en cada pasada.

Mientras escribes el rol no uses `molecule test`, que borra el contenedor justo cuando quieres mirar dentro. Usa `molecule converge` para aplicar, `molecule login` para entrar y `molecule destroy` cuando termines.

## Lo que el contenedor no te va a decir

Un contenedor sirve para paquetes, ficheros, plantillas y usuarios, que es buena parte de lo que hace un rol. No tiene tu kernel y, aunque aquí arranca systemd (a costa de ser un contenedor privilegiado), no se comporta como el de un servidor. Si tu rol toca nftables, monta discos o depende a fondo de unidades de systemd, pruébalo en una máquina virtual, porque un verde en contenedor te daría una tranquilidad falsa.

Tampoco montes una matriz de seis distribuciones por si acaso. Prueba las que dices soportar. Y un rol que solo instala un paquete no necesita escenario: con `ansible-lint` vas servido.

## Para seguir

Cuando esto funcione en tu equipo, mételo en el CI para que se ejecute en cada cambio. El flujo de GitHub Actions, la matriz de escenarios y la verificación con Testinfra están en la [página completa de la documentación](https://docs.frikiteam.es/doc/ansible/roles_testing/). Si todavía no has escrito tu primer playbook, empieza por [el de dos servidores y un fichero](ansible_base.md).
