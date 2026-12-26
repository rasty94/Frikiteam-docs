---
title: "NetApp sin clics: volúmenes con Ansible y avisos con Harvest antes de que se llene"
description: "Declarar un datastore NFS en un playbook, con su trampa al relanzarlo, y sacar de ONTAP las métricas que avisan a tiempo."
updated: 2026-12-26
---

El primer volumen lo creas en System Manager y son dos minutos. El número treinta también, y por el camino a alguno se le quedó otra política de snapshots o una regla de exportación más abierta de la cuenta. Te enteras el día del incidente.

Se arregla con dos piezas que no se pisan: Ansible hace los cambios y [Harvest](https://netapp.github.io/harvest/latest/) solo mira.

## El datastore, escrito

La colección oficial de NetApp habla con la REST API del cluster. Se instala así:

```bash
ansible-galaxy collection install netapp.ontap
pip install requests
```

Este playbook deja un volumen NFS listo para unos hipervisores: la export policy, la regla para su subred, el volumen y su crecimiento automático.

```yaml
- name: Datastore NFS en ONTAP
  hosts: localhost
  gather_facts: false
  vars:
    ontap_auth: &ontap_auth
      hostname: "{{ ontap_host }}"
      username: "{{ ontap_user }}"
      password: "{{ ontap_pass }}"
      https: true
      validate_certs: true
      use_rest: always

  tasks:
    - name: Export policy
      netapp.ontap.na_ontap_export_policy:
        <<: *ontap_auth
        state: present
        vserver: svm1
        name: pol_proxmox

    - name: Regla para la subred de hipervisores
      netapp.ontap.na_ontap_export_policy_rule:
        <<: *ontap_auth
        state: present
        vserver: svm1
        policy_name: pol_proxmox
        client_match: 10.0.10.0/24
        protocol: ['nfs4']
        ro_rule: ['sys']
        rw_rule: ['sys']
        super_user_security: ['sys']

    - name: Volumen
      netapp.ontap.na_ontap_volume:
        <<: *ontap_auth
        state: present
        vserver: svm1
        name: vol_proxmox_01
        aggregate_name: aggr1_nodo1
        size: 500
        size_unit: gb
        junction_path: /vol_proxmox_01
        policy: pol_proxmox
        snapshot_policy: default

    - name: Crecimiento hasta 800 GB
      netapp.ontap.na_ontap_volume_autosize:
        <<: *ontap_auth
        vserver: svm1
        volume: vol_proxmox_01
        mode: grow
        maximum_size: 800g
```

El crecimiento automático va en [su propio módulo](https://docs.ansible.com/projects/ansible/latest/collections/netapp/ontap/na_ontap_volume_autosize_module.html); `na_ontap_volume` no tiene parámetros para eso. La contraseña, cifrada con Ansible Vault.

> Aquí hay una trampa. Si el volumen crece solo por encima de 550 GB, el playbook sigue diciendo 500 y en la siguiente ejecución intentará encogerlo, porque la diferencia pasa del 10 % que el módulo tolera por defecto. Antes de relanzar, actualiza `size`. Y pasa siempre `--check --diff` primero.

El playbook está contrastado con el código de la colección, sin lanzarlo contra una cabina. Pruébalo en un volumen que no le importe a nadie.

## Que mire otro

Harvest consulta ONTAP y publica las métricas para Prometheus. Dale un usuario propio de solo lectura, con acceso `http`; la [guía de Harvest](https://netapp.github.io/harvest/latest/prepare-cdot-clusters/) detalla cómo crear un rol con los permisos justos. El de Ansible puede escribir, y no tiene por qué estar en el fichero de un recolector.

```yaml
Exporters:
  prometheus1:
    exporter: Prometheus
    local_http_addr: 0.0.0.0
    port_range: 13000-14000

Defaults:
  collectors:
    - Rest
    - RestPerf
    - Ems
  exporters:
    - prometheus1
  use_insecure_tls: false

Pollers:
  ontap-prod-01:
    datacenter: cpd-principal
    addr: cluster-mgmt.example.local
    auth_style: basic_auth
    username: harvest_ro
    password: "CAMBIAR_POR_SECRETO"
```

Cada poller ocupa un puerto del rango, por orden. Si reordenas los pollers cambian los puertos y en Prometheus parecerá que has perdido el histórico.

## Qué merece despertarte

Harvest trae paneles de sobra. Para alertas me quedaría con muy pocas, porque una alerta que salta a diario por algo que no vas a tocar acaba silenciada, y con ella las que sí importaban.

La primera es la ocupación de los agregados (`aggr_space_used_percent`), con aviso al 80 % y crítica al 90 %. Cuando un agregado se llena dejan de escribir todos sus volúmenes a la vez, y con volúmenes que crecen solos llega antes de lo que crees.

La segunda, la réplica: `snapmirror_lag_time` comparado con el retraso que te puedes permitir, y `snapmirror_labels{healthy="false"}` para las relaciones que ya han fallado.

Después, los eventos EMS graves (`ems_events`), que es donde aparecen los discos y las fuentes. La latencia (`volume_avg_latency`) y la CPU de los nodos (`node_cpu_busy`) las tendría en un panel antes que en una alerta, hasta saber qué es normal en tu cabina. Ojo con la latencia: viene en microsegundos, así que 10 ms son 10000.

Si Prometheus no recibe nada, pide a mano `/metrics` al puerto del poller desde la máquina de Prometheus. Casi siempre te dirá si el problema es de red o de Harvest.

## Para seguir

La [página completa de la documentación](https://docs.frikiteam.es/doc/storage/netapp/automation_monitoring/) añade consultas a la REST API con `curl` y una tabla de errores. Qué hacer cuando salta la alerta de réplica está en [SnapMirror y recuperación ante desastres](snapmirror_dr.md).
