---
title: "OpenStack Day-2 Operations: Maintenance and Production Management"
tags: ['openstack', 'monitoring', 'backups']
description: "Complete guide for Day-2 operations in OpenStack: upgrades, backups, monitoring, capacity planning, and incident response."
keywords: OpenStack, Day-2, operations, maintenance, upgrades, backups, monitoring, capacity planning, production, ops
updated: 2027-01-02
difficulty: intermediate
estimated_time: 41 min
category: Cloud Computing
status: published
last_reviewed: 2026-12-26
prerequisites: ["Basic DevOps knowledge"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# OpenStack — Day-2 Operations

## 🎯 Introduction

Day-2 Operations covers every operational task that comes after the initial OpenStack deployment. This guide covers:

- ✅ Upgrades and updates
- ✅ Backups and disaster recovery
- ✅ Monitoring and alerting
- ✅ Capacity planning
- ✅ Recurring troubleshooting
- ✅ Security management
- ✅ Performance tuning

## 📅 Recommended Maintenance Schedule

### Daily Tasks

```bash
# Automated health check (via cron)
0 9 * * * /usr/local/bin/openstack-health-check.sh

# Check critical services
openstack compute service list
openstack network agent list
openstack volume service list

# Review error logs
# Kolla logs to files, not stdout: docker logs is usually empty
grep -i error /var/log/kolla/nova/nova-compute.log | tail -n 50
grep -i error /var/log/kolla/neutron/neutron-openvswitch-agent.log | tail -n 50
```

### Weekly Tasks

```bash
# Review instances in ERROR before deleting anything
openstack server list --all-projects --status ERROR --long
# Delete one by one, after checking the cause: openstack server delete <ID>

# Clean up old snapshots (>30 days)
# Custom script, depending on your policy

# Verify backups
ls -lh /backups/openstack/ | tail -10

# Review resource usage
openstack hypervisor stats show   # removed in Nova microversion 2.88; on recent releases use openstack resource provider usage show
ceph df  # If Ceph is in use
```

### Monthly Tasks

```bash
# Refresh base images
# Download new Ubuntu, CentOS, etc. releases
# Upload to Glance and mark the old ones as deprecated

# Capacity review
# Check trends in Grafana
# Plan an expansion if needed

# Security updates
apt update && apt upgrade  # On every node
# Reconfigure OpenStack if anything changed
kolla-ansible -i /etc/kolla/multinode reconfigure
```

### Quarterly Tasks

```bash
# OpenStack upgrades (following the release cadence)
# See the Upgrades section below

# Disaster recovery drill
# Restore backups into a test environment

# Security review
# Audit users, roles and security groups
# Verify compliance
```

## 🔄 OpenStack Upgrades

### Upgrade Strategy

OpenStack ships a release every 6 months; SLURP releases (every other one, ~yearly) let you skip the intermediate one:

```
2024.1 Caracal (SLURP) → 2025.1 Epoxy (SLURP) → 2026.1 Gazpacho (SLURP)  # no-SLURP: 2024.2, 2025.2, 2026.2
```

**Recommendation**: SLURP to SLURP (skipping the intermediate) or release by release; never skip more. Check the supported paths in the release notes

### Pre-Upgrade Checklist

```bash
# 1. Check the current release
kolla-ansible --version
openstack --version

# 2. Full backup (see the Backups section)
./backup-openstack.sh

# 3. Check cluster health
kolla-ansible -i /etc/kolla/multinode prechecks

# 4. Read the release notes
# https://releases.openstack.org/

# 5. Prepare the maintenance window
# Notify users, schedule the downtime

# 6. Check Kolla image compatibility
# https://quay.io/repository/openstack.kolla/
```

### Upgrade Process (Kolla-Ansible)

```bash
# 1. Update Kolla-Ansible
pip install --upgrade git+https://opendev.org/openstack/kolla-ansible@stable/<target release>

# 2. Update Ansible dependencies
kolla-ansible install-deps

# 3. Add passwords for new services without losing the current ones
cp /etc/kolla/passwords.yml passwords.yml.old
cp ~/kolla-venv/share/kolla-ansible/etc_examples/kolla/passwords.yml passwords.yml.new
kolla-genpwd -p passwords.yml.new
kolla-mergepwd --old passwords.yml.old --new passwords.yml.new --final /etc/kolla/passwords.yml

# 4. Merge configuration
# Compare /etc/kolla/globals.yml against the new template
diff /etc/kolla/globals.yml \
  ~/kolla-venv/share/kolla-ansible/etc_examples/kolla/globals.yml

# 5. Pull the new images
kolla-ansible -i /etc/kolla/multinode pull

# 6. Prechecks
kolla-ansible -i /etc/kolla/multinode prechecks

# 7. Upgrade (no downtime when running HA)
kolla-ansible -i /etc/kolla/multinode upgrade

# 8. Post-upgrade checks
openstack service list
openstack compute service list
openstack network agent list

# 9. Launch a test instance
openstack server create --flavor m1.small --image cirros test-upgrade
```

### Rollback Strategy

```bash
# If the upgrade fails: Kolla-Ansible does not document downgrades and the database is
# already migrated. Go back to the previous release with the backup taken before upgrading

# 1. Stop the services
kolla-ansible -i /etc/kolla/multinode stop --yes-i-really-really-mean-it

# 2. Reinstall the previous Kolla-Ansible and recover globals.yml, inventory and passwords.yml
pip install --upgrade git+https://opendev.org/openstack/kolla-ansible@stable/<previous release>
kolla-ansible install-deps

# 3. Restore the database BEFORE starting the old services
# See the Backups section (Mariabackup)

# 4. Deploy the previous release
kolla-ansible -i /etc/kolla/multinode pull
kolla-ansible -i /etc/kolla/multinode deploy

# 5. Verify everything works
openstack server list
```

## 💾 Backups

### What to Back Up

| Component | What to Back Up | Frequency | Retention |
|-----------|-----------------|-----------|-----------|
| **MariaDB** | All databases | Daily | 30 days |
| **Config Files** | /etc/kolla | On change | 90 days |
| **Glance Images** | Images pool (Ceph) or /var/lib/glance | Weekly | 60 days |
| **Cinder Volumes** | Critical volumes | Per SLA | Per SLA |
| **Keystone** | User/role dump | Weekly | 90 days |

!!! tip "What Kolla-Ansible ships"
    The built-in route is [Mariabackup](https://docs.openstack.org/kolla-ansible/latest/admin/mariadb-backup-and-restore.html): `enable_mariabackup: true`, `reconfigure -t mariadb` and `kolla-ansible mariadb-backup -i <inventory>`. It leaves the backup in the `mariadb_backup` volume on one node: move it off. The script below is an alternative with logical dumps.

### MariaDB Backup Script

```bash
#!/bin/bash
# /usr/local/bin/backup-openstack-dbs.sh
# If a dump fails, the script stops here and never reaches the pruning of old backups
set -euo pipefail

BACKUP_DIR="/backups/openstack/mariadb"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30

mkdir -p $BACKUP_DIR

# Get the MariaDB password
# Anchor ^: the file has dozens of keys ending in database_password
DB_PASSWORD=$(awk '/^database_password:/ {print $2}' /etc/kolla/passwords.yml)

# Back up each database
for db in keystone placement glance nova nova_api nova_cell0 neutron cinder heat; do
  echo "Backing up $db..."
  docker exec mariadb mariadb-dump \
    -uroot -p"$DB_PASSWORD" \
    --single-transaction \
    --routines \
    --triggers \
    $db | gzip > $BACKUP_DIR/${db}_${DATE}.sql.gz
done

# Full backup (alternative)
docker exec mariadb mariadb-dump \
  -uroot -p"$DB_PASSWORD" \
  --all-databases \
  --single-transaction \
  --routines \
  --triggers | gzip > $BACKUP_DIR/all_databases_${DATE}.sql.gz

# Prune old backups
find $BACKUP_DIR -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete

echo "Backup completed: $BACKUP_DIR"
ls -lh $BACKUP_DIR | tail -5
```

### Restoring MariaDB

```bash
#!/bin/bash
# restore-openstack-db.sh
set -euo pipefail

BACKUP_FILE="/backups/openstack/mariadb/keystone_20260125_100000.sql.gz"
DB_NAME="keystone"
# Anchor ^: the file has dozens of keys ending in database_password
DB_PASSWORD=$(awk '/^database_password:/ {print $2}' /etc/kolla/passwords.yml)

# Stop the services using this DB
kolla-ansible -i /etc/kolla/multinode stop --tags keystone --yes-i-really-really-mean-it

# Restore
zcat $BACKUP_FILE | docker exec -i mariadb mariadb -uroot -p"$DB_PASSWORD" $DB_NAME

# Restart the services
kolla-ansible -i /etc/kolla/multinode deploy --tags keystone

# Verify
openstack user list
```

### Ceph Backups (if in use)

```bash
# Snapshot of each image (it lives in the same cluster: not a backup)
rbd snap create images/<image-name>@backup-$(date +%Y%m%d)
rbd snap create volumes/<volume-name>@backup-$(date +%Y%m%d)

# First time: full copy outside the cluster
rbd export images/<image-name>@backup-$(date +%Y%m%d) /backups/ceph/image-$(date +%Y%m%d).raw

# Afterwards, only the changes since the previous snapshot
rbd export-diff --from-snap backup-<previous-date> images/<image-name>@backup-$(date +%Y%m%d) /backups/ceph/image-diff-$(date +%Y%m%d).diff

# Automate it with cron
0 2 * * * /usr/local/bin/backup-ceph-pools.sh
```

### Disaster Recovery Plan

```markdown
## DR Procedure (RTO: 4 hours, RPO: 24 hours)

1. **Prepare the replacement infrastructure** (1h)
   - Provision hardware/VMs
   - Set up basic networking

2. **Restore the controllers** (1.5h)
   - Fresh Kolla-Ansible deploy
   - Restore /etc/kolla
   - Restore MariaDB from backup

3. **Restore the Compute nodes** (30min)
   - Deploy nova-compute
   - Sync with the DB

4. **Restore Storage** (30min)
   - Restore the Ceph cluster, or
   - Mount the storage backends

5. **Verification** (30min)
   - Launch test instances
   - Check access to volumes and images
   - Test connectivity
```

## 📊 Monitoring and Alerting

### Monitoring Stack

```yaml
Prometheus:  # Metrics
  - OpenStack Exporter
  - Ceph Exporter (MGR module)
  - Node Exporter (hardware)
  - cAdvisor (containers)
  
Grafana:  # Visualization
  - Dashboards pre-configured by Kolla
  - Custom dashboards

OpenSearch + OpenSearch Dashboards:  # Centralized logs
  - Logs from every OpenStack service
  - Event correlation

Alertmanager:  # Alerts
  - PagerDuty/Slack/Email
  - Escalation policies
```

### Key Metrics to Monitor

```yaml
Compute (Nova):
  - Hypervisor utilization (CPU, RAM, disk)
  - Instance count per tenant
  - Failed instance spawns
  - Instance migration errors
  
Network (Neutron):
  - Agent status (all should be UP)
  - Router count
  - Floating IP exhaustion
  - DHCP failures
  
Storage (Cinder + Ceph):
  - Volume creation failures
  - Ceph health (HEALTH_OK)
  - OSD utilization
  - Slow ops
  
Database:
  - MariaDB connections
  - Query latency
  - Galera cluster status
  
APIs:
  - Response time per endpoint
  - Error rate (4xx, 5xx)
  - Request rate
```

### Critical Alerts (Examples)

```yaml
# prometheus-alerts.yml

groups:
  - name: openstack_critical
    rules:
      - alert: HypervisorDown
        expr: openstack_nova_agent_state{service="nova-compute"} == 0
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Hypervisor {{ $labels.hostname }} is down"
      
      - alert: CephHealthError
        expr: ceph_health_status == 2
        for: 5m
        labels:
          severity: critical
        annotations:
          summary: "Ceph cluster is in HEALTH_ERR state"
```

## 📈 Capacity Planning

### Capacity Calculation

```python
# capacity_calculator.py

def calculate_capacity(current_vms, growth_rate_monthly, months):
    """
    Calculates the future capacity required
    
    Args:
        current_vms: current VMs
        growth_rate_monthly: monthly growth rate in % (e.g. 10 = 10%)
        months: months to project
    """
    future_vms = current_vms * ((1 + growth_rate_monthly/100) ** months)
    
    # Assuming an average of 4 vCPUs and 8GB RAM per VM
    vcpus_needed = future_vms * 4
    ram_gb_needed = future_vms * 8
    
    # With 1.5x CPU overcommit and 1.2x RAM
    physical_cores = vcpus_needed / 1.5
    physical_ram_gb = ram_gb_needed / 1.2
    
    print(f"Projection over {months} months:")
    print(f"  Estimated VMs: {int(future_vms)}")
    print(f"  vCPUs needed: {int(vcpus_needed)}")
    print(f"  Physical cores: {int(physical_cores)}")
    print(f"  Physical RAM: {int(physical_ram_gb)} GB")
    print(f"  Servers needed (32c, 256GB): {int(physical_ram_gb / 256) + 1}")

# Example
calculate_capacity(current_vms=500, growth_rate_monthly=5, months=12)
```

### Monitoring Trends

```text
# Query Prometheus to see usage trends
# Instance growth (last 30 days)
delta(openstack_nova_running_vms[30d])

# Average hypervisor utilization
avg(openstack_nova_vcpus_used / openstack_nova_vcpus_available) * 100

# Capacity projection (example with Grafana)
# Find out when 80% utilization will be reached
```

### When to Scale

| Metric | Expansion Threshold |
|--------|---------------------|
| Hypervisor CPU | >70% sustained average |
| Hypervisor RAM | >80% sustained average |
| Disk Storage | >75% used |
| Ceph OSDs | >70% used (any OSD) |
| Network bandwidth | >60% sustained peak |
| Failed spawns | >5% of attempts |

## 🔒 Security Management

### Post-Deployment Security Hardening

```bash
# 1. Enable TLS on every API
# See the deployment guide

# 2. Rotate passwords: not all of them change with a reconfigure
# database_password and rabbitmq_password need manual steps first; without them you break the cluster
# https://docs.openstack.org/kolla-ansible/latest/admin/password-rotation.html

# 3. Audit inactive users
openstack user list --long
# Disable users inactive for more than 90 days
openstack user set --disable <user-id>

# 4. Review permissive security groups
openstack security group list --all-projects
openstack security group rule list default
# Remove any unnecessary 0.0.0.0/0 rules

# 5. Enable audit logging
```
```ini
# Keystone emits its own CADF notifications; in /etc/kolla/config/keystone/keystone.conf:
[oslo_messaging_notifications]
driver = log
```

```bash
kolla-ansible -i /etc/kolla/multinode reconfigure --tags keystone
```

### Patch Management

```bash
# Automate it with Ansible
# Create the playbook patch-openstack.yml:

---
- hosts: all
  become: yes
  tasks:
    - name: Update all packages
      apt:
        upgrade: dist
        update_cache: yes
      when: ansible_os_family == "Debian"
    
    - name: Check if reboot required
      stat:
        path: /var/run/reboot-required
      register: reboot_required
    
    - name: Reboot if needed
      reboot:
        reboot_timeout: 300
      when: reboot_required.stat.exists

# Run it in a rolling fashion (one node at a time). The playbook reboots the node:
# drain it FIRST (see "Drain a Compute Node")
ansible-playbook -i inventory patch-openstack.yml --limit compute01
# Wait for it to come back, re-enable the service and repeat for each compute node
```

## 🚨 Incident Response

### Procedure for a Critical Outage

```markdown
## Incident Response Runbook

### Severity 1: Core Service Down (RTO: 1 hour)

1. **Detection** (0-5 min)
   - Monitoring alert
   - Check the scope: `openstack service list`

2. **Communication** (5-10 min)
   - Notify stakeholders
   - Update the status page

3. **Diagnosis** (10-20 min)
   - `docker ps -a` - find containers that are down
   - `tail /var/log/kolla/<service>/*.log` - identify the root cause
   - `ceph -s` if it is a storage issue

4. **Mitigation** (20-40 min)
   - Restart services: `docker restart <service>`
   - Failover to standby (if running HA)
   - Roll back if there was a recent upgrade

5. **Resolution** (40-60 min)
   - Permanent fix
   - Verify end-to-end functionality
   - Launch test instance

6. **Post-Mortem** (after the incident)
   - Root cause analysis
   - Prevent recurrence
   - Update the runbooks
```

### Audit Logs

```ini
# Keystone CADF auditing (there is no [audit] section in keystone.conf)
# /etc/kolla/config/keystone/keystone.conf
[DEFAULT]
notification_format = cadf
[oslo_messaging_notifications]
driver = log

# Review the audit trail
# With driver = log the events go to the Keystone log:
# grep 'identity\.' /var/log/kolla/keystone/*.log

# Examples of events worth auditing:
# - User creation/deletion
# - Role changes
# - Failed logins
# - Quota changes
```

## 🎓 Runbooks for Common Operations

### Adding a New Compute Node

```bash
# 1. Prepare the hardware and OS
# 2. Configure networking (see the deployment guide)
# 3. Add it to the inventory
vim /etc/kolla/multinode
# Add compute03 under [compute]

# 4. Deploy only on the new node
kolla-ansible bootstrap-servers -i /etc/kolla/multinode --limit compute03
kolla-ansible pull -i /etc/kolla/multinode --limit compute03
kolla-ansible -i /etc/kolla/multinode deploy --limit compute03

# 5. Verify
openstack hypervisor list
```

### Draining a Compute Node (Maintenance)

```bash
# 1. Disable scheduling
openstack compute service set --disable compute01 nova-compute \
  --disable-reason "Scheduled maintenance"

# 2. Migrate the instances
# List the instances running on the host
openstack server list --all-projects --host compute01

# Live-migrate each one (all of them, not only your project's)
for vm in $(openstack server list --all-projects --host compute01 -f value -c ID); do
  openstack server migrate --live-migration $vm --wait
done

# 3. Confirm no VMs are left (stopped ones need a cold migration and "openstack server migration confirm")
openstack server list --all-projects --host compute01

# 4. Proceed with the maintenance
# Reboot, patch, etc.

# 5. Re-enable it
openstack compute service set --enable compute01 nova-compute
```

### Cleaning Up Orphaned Resources

```bash
#!/bin/bash
# cleanup-orphaned-resources.sh
# List only. A loose port may be a VIP, and an unused floating IP may be a reserved one.

echo "1. Ports:"
openstack port list --long

echo "2. Volumes in ERROR:"
openstack volume list --all-projects --status error

echo "3. Unassigned floating IPs:"
openstack floating ip list --status DOWN
# Delete by hand, one by one, what you confirm is not needed
```

## 📚 References

- [OpenStack Operations Guide](https://docs.openstack.org/operations-guide/)
- [Kolla-Ansible Operations](https://docs.openstack.org/kolla-ansible/latest/user/operating-kolla.html)
- [Kolla-Ansible Upgrade](https://docs.openstack.org/kolla-ansible/latest/user/operating-kolla.html)

---

!!! success "Day-2 Operations in Place"
    With these practices, your OpenStack cloud is ready for long-term production use.

!!! tip "Automation"
    Automate as much as possible with Ansible, scripts and proactive monitoring.
- [Keystone: event notifications (CADF)](https://docs.openstack.org/keystone/latest/admin/event_notifications.html)
- [OpenStack - Open and Scalable Cloud Infrastructure](openstack_base.md)
- [OpenStack Troubleshooting: Common Issues and Solutions](troubleshooting_openstack.md)
- [OpenStack Deployment with Kolla-Ansible: Complete Production Guide](kolla_deployment.md)
