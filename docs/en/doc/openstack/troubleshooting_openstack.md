---
title: "OpenStack Troubleshooting: Common Issues and Solutions"
tags: ['openstack', 'troubleshooting']
description: "Comprehensive troubleshooting guide for OpenStack. Diagnose and fix common problems with Nova, Neutron, Cinder, Glance, and more."
keywords: OpenStack, troubleshooting, debugging, errors, Nova, Neutron, Cinder, Glance, Keystone, logs, diagnostics
updated: 2027-01-02
difficulty: intermediate
estimated_time: 38 min
category: Cloud Computing
status: published
last_reviewed: 2026-12-26
prerequisites: ["Basic DevOps knowledge"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Troubleshooting OpenStack

## 🎯 Diagnostic Methodology

### General Workflow

```mermaid
graph TD
    A[Problem Detected] --> B{Specific service?}
    B -->|Yes| C[Check service logs]
    B -->|No| D[Check global status]
    C --> E[Identify errors]
    D --> F[openstack service list]
    E --> G[Search this guide]
    F --> G
    G --> H{Solution found?}
    H -->|Yes| I[Apply fix]
    H -->|No| J[Check official docs]
    I --> K[Verify resolution]
    J --> K
```

### Essential Diagnostic Commands

```bash
# Overall service status
openstack endpoint list
openstack service list
openstack compute service list
openstack network agent list
openstack volume service list

# Container logs
# With Kolla most services do not log to stdout: the logs are in /var/log/kolla/
ls /var/log/kolla/
tail -n 100 -f /var/log/kolla/nova/nova-compute.log

# Container status
docker ps -a
docker stats

# System logs
journalctl -u docker -f
tail -f /var/log/kolla/*/*.log
```

## 🔴 Keystone Issues (Authentication)

### Error: "Unable to establish connection"

**Symptom**:
```bash
$ openstack server list
Unable to establish connection to http://10.0.20.100:5000/v3
```

**Diagnosis**:

```bash
# Check whether Keystone is running
docker ps | grep keystone

# Check the logs
tail -n 100 /var/log/kolla/keystone/*.log

# Check the port
netstat -tulpn | grep 5000
```

**Solutions**:

```bash
# 1. Restart Keystone
docker restart keystone_api keystone_httpd

# 2. If the container does not exist
kolla-ansible deploy -i /etc/kolla/multinode --tags keystone

# 3. Check the VIP (if running HA)
ip addr show | grep 10.0.20.100

# 4. Check haproxy
tail -n 100 /var/log/kolla/haproxy/*.log
```

### Error: "The request you have made requires authentication"

**Symptom**:
```text
$ openstack server list
The request you have made requires authentication. (HTTP 401)
```

**Diagnosis**:

```bash
# Check credentials
cat /etc/kolla/admin-openrc.sh
echo $OS_AUTH_URL
echo $OS_PASSWORD

# Check the token
openstack token issue
```

**Solutions**:

```bash
# 1. Reload credentials
source /etc/kolla/admin-openrc.sh

# 2. Confirm the password is correct
grep keystone_admin_password /etc/kolla/passwords.yml

# 3. Last resort: reset the admin password.
# Careful: bootstrap CHANGES the password. Use keystone_admin_password from passwords.yml
docker exec -it keystone_api keystone-manage bootstrap --bootstrap-password '<keystone_admin_password>'
```

### Error: "EndpointNotFound: publicURL endpoint not found"

**Symptom**:
Services cannot find other services' endpoints.

**Diagnosis**:

```bash
# List endpoints
openstack endpoint list

# Check the catalog
openstack catalog list
```

**Solutions**:

```bash
# Recreate the endpoints
kolla-ansible deploy -i /etc/kolla/multinode --tags keystone

# Check the VIP configuration
grep kolla_internal_vip_address /etc/kolla/globals.yml
```

## 🖥️ Nova Issues (Compute)

### Error: "No valid host was found"

**Symptom**:
```bash
$ openstack server create ...
No valid host was found. There are not enough hosts available.
```

**Diagnosis**:

```bash
# Check hypervisors
openstack hypervisor list
openstack hypervisor show <id>

# Check available resources
openstack hypervisor stats show   # removed in Nova microversion 2.88; on recent releases use openstack resource provider usage show

# Check compute service status
openstack compute service list

# Scheduler logs
grep -i "no valid host" /var/log/kolla/nova/nova-scheduler.log
```

**Common causes**:

1. **Insufficient resources**:
```bash
# Review resources
openstack hypervisor stats show   # removed in Nova microversion 2.88; on recent releases use openstack resource provider usage show

# Fix: add more compute nodes or clean up instances
```

2. **Compute service DOWN**:
```bash
# Review services
openstack compute service list

# Fix: restart the service
# On compute01:
docker restart nova_compute
```

3. **Placement filters too restrictive**:
```bash
# Review active filters
docker exec nova_scheduler grep enabled_filters /etc/nova/nova.conf

# Temporarily disable filters (debugging only)
# Edit /etc/kolla/config/nova/nova-scheduler.conf:
```
```ini
[filter_scheduler]
enabled_filters = AvailabilityZoneFilter,ComputeFilter
```

```bash
# Reconfigure
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova
```

### Error: Instance stuck in ERROR state

**Symptom**:
```text
$ openstack server list
+--------------------------------------+------+--------+------------------+
| ID                                   | Name | Status | Networks         |
+--------------------------------------+------+--------+------------------+
| 123...                               | vm1  | ERROR  | N/A (Network...) |
+--------------------------------------+------+--------+------------------+
```

**Diagnosis**:

```bash
# Review the error details
openstack server show <server-id>

# Review nova-compute logs
grep <server-id> /var/log/kolla/nova/nova-compute.log

# Review the fault message
openstack server show <server-id> -f value -c fault
```

**Solutions by error**:

1. **"Insufficient memory"**:
```ini
# Adjust overcommit in /etc/kolla/config/nova/nova-compute.conf
[DEFAULT]
# Allow 2x overcommit
ram_allocation_ratio = 2.0
cpu_allocation_ratio = 4.0
```

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova
```

2. **"Volume attachment failed"**:
```bash
# Check cinder
openstack volume list
tail -n 100 /var/log/kolla/cinder/cinder-volume.log
```

### Issue: VNC console not working

**Symptom**:
The instance console cannot be reached from Horizon.

**Diagnosis**:

```bash
# Get the console URL
openstack console url show <server-id>

# Check novncproxy
docker ps | grep novncproxy
tail -n 100 /var/log/kolla/nova/nova-novncproxy.log

# Check the configuration
docker exec nova_compute grep -A5 "\[vnc\]" /etc/nova/nova.conf
```

**Solutions**:

```ini
# Make sure novncproxy_base_url is reachable
# In /etc/kolla/config/nova.conf (Kolla override merged into nova.conf):
[vnc]
novncproxy_base_url = http://192.168.100.100:6080/vnc_auto.html
```

```bash
# Reconfigure
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova

# Check the firewall
sudo ufw allow 6080/tcp
```

## 🌐 Neutron Issues (Networking)

### Error: "Network is not available"

**Symptom**:
Instances cannot be created on a network.

**Diagnosis**:

```bash
# Review the network status
openstack network show <network-id>

# Review agents
openstack network agent list

# Check the DHCP agent
tail -n 100 /var/log/kolla/neutron/neutron-dhcp-agent.log

# Check the L3 agent
tail -n 100 /var/log/kolla/neutron/neutron-l3-agent.log
```

**Solutions**:

```bash
# 1. Restart the agents
docker restart neutron_dhcp_agent
docker restart neutron_l3_agent
docker restart neutron_openvswitch_agent

# 2. Recreate the DHCP ports
openstack network agent remove network --dhcp <dhcp-agent-id> <network-id>
openstack network agent add network --dhcp <dhcp-agent-id> <network-id>

# 3. Check the external network configuration
openstack network show public1 --fit-width
# It must have: router:external=True
```

### Issue: Instances without an IP (DHCP)

**Symptom**:
The instance is created but gets no IP address.

**Diagnosis**:

```bash
# Review ports
openstack port list --server <server-id>

# Review DHCP logs
grep <port-id> /var/log/kolla/neutron/neutron-dhcp-agent.log

# Check the network namespace
sudo ip netns
sudo ip netns exec qdhcp-<network-id> ip addr
```

**Solutions**:

```bash
# 1. Restart the DHCP agent
docker restart neutron_dhcp_agent

# 2. Check the port binding (binding_failed points at the L2 agent on the compute node)
# Do not delete an instance's port: it loses its IP and a reboot will not recreate it
openstack port show <port-id> -c binding_vif_type -c status

# 3. Check the subnet
openstack subnet show <subnet-id>
# enable_dhcp must be True
```

### Issue: No external connectivity (Floating IPs)

**Symptom**:
Floating IP assigned but no connectivity.

**Diagnosis**:

```bash
# Check the router
openstack router show <router-id>

# Check the gateway
openstack router show <router-id> -f value -c external_gateway_info

# Check NAT inside the namespace
sudo ip netns exec qrouter-<router-id> iptables -t nat -L

# Traceroute from the instance
```

**Solutions**:

```bash
# 1. Check the external gateway
openstack router set <router-id> --external-gateway public1

# 2. Check security groups
openstack security group rule list default

# Add an ICMP rule if missing:
openstack security group rule create \
  --protocol icmp \
  --ingress \
  default

# 3. Check the physical bridge
# On the network node:
sudo ovs-vsctl show
# br-ex must have the external interface
```

### Error: "External network <uuid> is not reachable from subnet <uuid>"

**Solution**:

```bash
# Configure the router correctly
openstack router set <router-id> \
  --external-gateway <external-network-id> \
  --fixed-ip subnet=<external-subnet-id>,ip-address=192.168.100.10
```

## 💾 Cinder Issues (Volumes)

### Error: "Volume backend unavailable"

**Symptom**:
```text
$ openstack volume create --size 10 test
Volume backend unavailable (HTTP 500)
```

**Diagnosis**:

```bash
# Review Cinder services
openstack volume service list

# Review the logs
tail -n 100 /var/log/kolla/cinder/cinder-volume.log
tail -n 100 /var/log/kolla/cinder/cinder-scheduler.log

# Check the backend
docker exec cinder_volume cinder-manage service list
```

**Solutions by backend**:

#### Ceph RBD:

```bash
# Check connectivity to Ceph
docker exec cinder_volume ceph -s --id cinder

# Check the keyring
docker exec cinder_volume cat /etc/ceph/ceph.client.cinder.keyring

# Check the pool
docker exec cinder_volume rbd ls volumes

# Restart the service
docker restart cinder_volume
```

#### LVM:

```bash
# Check the volume group
sudo vgs
sudo lvs

# Check free space
sudo vgs cinder-volumes

# Extend the VG if needed. /dev/sdb must be an empty disk: check with lsblk -f
lsblk -f /dev/sdb
sudo vgextend cinder-volumes /dev/sdb
```

### Issue: Volume stuck in "attaching"

**Symptom**:
The volume never attaches to the instance.

**Diagnosis**:

```bash
# Review the state
openstack volume show <volume-id>

# Review the connections
openstack volume show <volume-id> -c attachments

# nova-compute logs
grep <volume-id> /var/log/kolla/nova/nova-compute.log
```

**Solutions**:

```bash
# 1. Forced detach. --detached and --state only change the database, they disconnect nothing:
# first check that the volume is not in use on the compute node
openstack volume set --detached <volume-id>

# 2. Reset the state
openstack volume set --state available <volume-id>

# 3. Restart the services
docker restart cinder_volume nova_compute

# 4. If using Ceph, check rbd
rbd ls volumes
rbd status volumes/volume-<uuid>
```

## 🖼️ Glance Issues (Images)

### Error: "Image upload failed"

**Symptom**:
Images cannot be uploaded.

**Diagnosis**:

```bash
# Review the logs
tail -n 100 /var/log/kolla/glance/glance-api.log

# Check disk space
df -h

# If using Ceph
docker exec glance_api rbd ls images
```

**Solutions**:

```bash
# 1. Check the backend
docker exec glance_api grep -A10 "\[glance_store\]" /etc/glance/glance-api.conf

# 2. Review the images before freeing space
openstack image list --long

# 3. If using Ceph, check the permissions
ceph auth get client.glance
```

### Issue: Corrupted image

**Symptom**:
Instances fail to boot from an image.

**Diagnosis**:

```bash
# Check the checksum
openstack image show <image-id> -c checksum

# Download and verify
openstack image save --file /tmp/test.img <image-id>
md5sum /tmp/test.img

# If using Ceph
rbd export images/<image-uuid> /tmp/test-from-ceph.img
md5sum /tmp/test-from-ceph.img
```

**Solutions**:

```bash
# Re-upload the image
openstack image create \
  --file /path/to/image.qcow2 \
  --disk-format qcow2 \
  --container-format bare \
  --public \
  --property hw_disk_bus=scsi \
  --property hw_scsi_model=virtio-scsi \
  new-image-name

# Delete the old one only once the new one is active
openstack image delete <image-id>
```

## 🔥 Heat Issues (Orchestration)

### Error: "Resource CREATE failed"

**Diagnosis**:

```bash
# Review the stack details
openstack stack show <stack-name>

# Review the resources
openstack stack resource list <stack-name>

# Review the events
openstack stack event list <stack-name>

# Review the logs
tail -n 100 /var/log/kolla/heat/heat-engine.log
```

**Solution**:

```bash
# Review the template
openstack stack template show <stack-name> > /tmp/template.yaml

# Validate the syntax
openstack orchestration template validate -t /tmp/template.yaml

# First, update the stack with the fixed template
openstack stack update -t /tmp/template-fixed.yaml <stack-name>

# Recreating it destroys ALL its resources, volumes and data included
# Back up first: openstack stack resource list <stack-name>
openstack stack delete <stack-name>
openstack stack create -t /tmp/template-fixed.yaml new-stack
```

## 🔧 Diagnostic Tools

### Health Check Script

```bash
#!/bin/bash
# openstack-health-check.sh

echo "=== OpenStack Health Check ==="
echo

echo "1. Keystone (Identity)"
openstack token issue &> /dev/null && echo "✅ OK" || echo "❌ FAIL"

echo "2. Nova (Compute)"
openstack hypervisor list &> /dev/null && echo "✅ OK" || echo "❌ FAIL"

echo "3. Neutron (Network)"
openstack network agent list &> /dev/null && echo "✅ OK" || echo "❌ FAIL"

echo "4. Cinder (Volume)"
openstack volume service list &> /dev/null && echo "✅ OK" || echo "❌ FAIL"

echo "5. Glance (Image)"
openstack image list &> /dev/null && echo "✅ OK" || echo "❌ FAIL"

echo
echo "=== Service Status ==="
openstack compute service list
echo
openstack network agent list
echo
openstack volume service list
```

### Cleanup Script

```bash
#!/bin/bash
# cleanup-stale-resources.sh

echo "Cleaning up orphaned resources..."

# List ports without a device (empty Device Owner column). Nothing is deleted:
# some may be VIPs or ports created on purpose. Review each one
for port in $(openstack port list --long -f value -c ID -c "Device Owner" | awk 'NF==1 {print $1}'); do
  openstack port show $port -c id -c name -c fixed_ips
done

# Delete routers with no gateway
for router in $(openstack router list -f value -c ID); do
  gw=$(openstack router show $router -f value -c external_gateway_info)
  if [ "$gw" == "None" ]; then
    echo "Router $router has no gateway"
  fi
done

# Delete old images stuck in 'queued' state
openstack image list --property status=queued --sort created_at:asc
```

## 📊 Important Logs

### Log Locations

```text
# Kolla logs (on each node)
/var/log/kolla/<servicio>/

# Container logs
docker logs <contenedor>

# System logs
journalctl -u docker
/var/log/syslog
/var/log/messages
```

### Debug Levels

Edit `/etc/kolla/config/<servicio>/<servicio>.conf`:

```ini
[DEFAULT]
debug = True
log_date_format = %Y-%m-%d %H:%M:%S
```

Reconfigure:

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode --tags <servicio>
```

## 📚 References

- [OpenStack Operations Guide](https://docs.openstack.org/operations-guide/)
- [Kolla-Ansible Troubleshooting](https://docs.openstack.org/kolla-ansible/latest/user/troubleshooting.html)
- [OpenStack Logging](https://docs.openstack.org/oslo.log/latest/)
- [Kolla Ansible: advanced configuration (overrides)](https://docs.openstack.org/kolla-ansible/latest/admin/advanced-configuration.html)
- [Kolla Ansible: Nova (consoles)](https://docs.openstack.org/kolla-ansible/latest/reference/compute/nova-guide.html)
- [Nova: configuration reference](https://docs.openstack.org/nova/latest/configuration/config.html)
- [OpenStack CLI: port](https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/port.html)
- [OpenStack CLI: volume](https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/volume.html)
- [Heat: orchestration template validate](https://docs.openstack.org/python-heatclient/latest/cli/orchestration.html)

## 🎓 Next Steps

1. **Proactive monitoring**: See [Day-2 Operations](day2.md)
2. **Ceph troubleshooting**: See [Troubleshooting Ceph](../storage/ceph/troubleshooting_ceph.md)

---

!!! tip "Golden Rule"
    Read the logs in `/var/log/kolla/<service>/` before restarting anything. With Kolla, `docker logs` is usually empty.

!!! warning "Production Data"
    Never run destructive commands (delete, reset-state) without a backup first.
