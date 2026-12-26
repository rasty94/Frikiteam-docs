---
title: "NetApp without clicks: volumes with Ansible and Harvest alerts before it fills up"
description: "Declare an NFS datastore in a playbook, with its rerun trap, and pull from ONTAP the metrics that warn you in time."
updated: 2026-12-26
---

You create the first volume in System Manager and it takes two minutes. So does number thirty, and along the way one of them got a different snapshot policy or an export rule more open than it should be. You find out on the day of the incident.

It's fixed with two pieces that don't step on each other: Ansible makes the changes and [Harvest](https://netapp.github.io/harvest/latest/) only watches.

## The datastore, written down

NetApp's official collection talks to the cluster's REST API. Install it like this:

```bash
ansible-galaxy collection install netapp.ontap
pip install requests
```

This playbook leaves an NFS volume ready for some hypervisors: the export policy, the rule for their subnet, the volume and its automatic growth.

```yaml
- name: NFS datastore on ONTAP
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

    - name: Rule for the hypervisor subnet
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

    - name: Volume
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

    - name: Growth up to 800 GB
      netapp.ontap.na_ontap_volume_autosize:
        <<: *ontap_auth
        vserver: svm1
        volume: vol_proxmox_01
        mode: grow
        maximum_size: 800g
```

Automatic growth lives in [its own module](https://docs.ansible.com/projects/ansible/latest/collections/netapp/ontap/na_ontap_volume_autosize_module.html); `na_ontap_volume` has no parameters for it. Keep the password encrypted with Ansible Vault.

> There's a trap here. If the volume grows on its own past 550 GB, the playbook still says 500 and on the next run it will try to shrink it, because the difference exceeds the 10 % the module tolerates by default. Update `size` before running it again. And always run `--check --diff` first.

The playbook was checked against the collection's code, without running it against an array. Try it on a volume nobody cares about.

## Let something else do the watching

Harvest queries ONTAP and publishes the metrics for Prometheus. Give it its own read-only user, with `http` access; the [Harvest guide](https://netapp.github.io/harvest/latest/prepare-cdot-clusters/) explains how to create a role with just the permissions needed. The Ansible one can write, and has no business being in a collector's config file.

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

Each poller takes a port from the range, in order. If you reorder the pollers the ports change and in Prometheus it will look as if you've lost your history.

## What's worth waking you up

Harvest ships with plenty of dashboards. For alerts I'd keep very few, because an alert that fires daily over something you won't touch ends up silenced, and the ones that mattered go with it.

The first is aggregate usage (`aggr_space_used_percent`), warning at 80 % and critical at 90 %. When an aggregate fills up all its volumes stop writing at once, and with volumes that grow on their own it arrives sooner than you think.

The second is replication: `snapmirror_lag_time` compared with the delay you can afford, and `snapmirror_labels{healthy="false"}` for relationships that have already failed.

Then the serious EMS events (`ems_events`), which is where disks and power supplies show up. Latency (`volume_avg_latency`) and node CPU (`node_cpu_busy`) I'd keep on a dashboard rather than in an alert, until you know what's normal on your array. Careful with latency: it comes in microseconds, so 10 ms is 10000.

If Prometheus receives nothing, request `/metrics` by hand on the poller's port from the Prometheus machine. It will almost always tell you whether the problem is the network or Harvest.

## Further reading

The [full documentation page](https://docs.frikiteam.es/en/doc/storage/netapp/automation_monitoring/) adds REST API queries with `curl` and an error table. What to do when the replication alert fires is in [SnapMirror and disaster recovery](snapmirror_dr.md).
