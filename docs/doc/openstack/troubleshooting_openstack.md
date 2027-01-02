---
title: "Resolución de problemas en OpenStack: fallos frecuentes y soluciones"
tags: ['openstack', 'troubleshooting']
description: "Guía práctica de diagnóstico en OpenStack: cómo investigar y resolver problemas habituales en Nova, Neutron, Cinder, Glance y Keystone."
keywords: OpenStack, troubleshooting, debugging, errors, Nova, Neutron, Cinder, Glance, Keystone, logs, diagnostics
updated: 2027-01-02
difficulty: intermediate
estimated_time: 38 min
category: Cloud Computing
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conocimientos básicos de DevOps"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Troubleshooting OpenStack

## 🎯 Metodología de Diagnóstico

### Workflow General

```mermaid
graph TD
    A[Problema Detectado] --> B{¿Servicio específico?}
    B -->|Sí| C[Verificar logs del servicio]
    B -->|No| D[Verificar estado global]
    C --> E[Identificar errores]
    D --> F[openstack service list]
    E --> G[Buscar en esta guía]
    F --> G
    G --> H{¿Solución encontrada?}
    H -->|Sí| I[Aplicar fix]
    H -->|No| J[Revisar docs oficiales]
    I --> K[Verificar resolución]
    J --> K
```

### Comandos Esenciales de Diagnóstico

```bash
# Estado general de servicios
openstack endpoint list
openstack service list
openstack compute service list
openstack network agent list
openstack volume service list

# Logs de contenedores
# En Kolla casi ningún servicio escribe en stdout: los logs están en /var/log/kolla/
ls /var/log/kolla/
tail -n 100 -f /var/log/kolla/nova/nova-compute.log

# Estado de contenedores
docker ps -a
docker stats

# Logs del sistema
journalctl -u docker -f
tail -f /var/log/kolla/*/*.log
```

## 🔴 Problemas de Keystone (Autenticación)

### Error: "Unable to establish connection"

**Síntoma**:
```bash
$ openstack server list
Unable to establish connection to http://10.0.20.100:5000/v3
```

**Diagnóstico**:

```bash
# Verificar si Keystone está corriendo
docker ps | grep keystone

# Verificar logs
tail -n 100 /var/log/kolla/keystone/*.log

# Verificar puerto
netstat -tulpn | grep 5000
```

**Soluciones**:

```bash
# 1. Reiniciar Keystone
docker restart keystone_api keystone_httpd

# 2. Si no existe el contenedor
kolla-ansible deploy -i /etc/kolla/multinode --tags keystone

# 3. Verificar VIP (si es HA)
ip addr show | grep 10.0.20.100

# 4. Verificar haproxy
tail -n 100 /var/log/kolla/haproxy/*.log
```

### Error: "The request you have made requires authentication"

**Síntoma**:
```text
$ openstack server list
The request you have made requires authentication. (HTTP 401)
```

**Diagnóstico**:

```bash
# Verificar credenciales
cat /etc/kolla/admin-openrc.sh
echo $OS_AUTH_URL
echo $OS_PASSWORD

# Verificar token
openstack token issue
```

**Soluciones**:

```bash
# 1. Recargar credenciales
source /etc/kolla/admin-openrc.sh

# 2. Verificar password correcta
grep keystone_admin_password /etc/kolla/passwords.yml

# 3. Último recurso: restablecer la contraseña de admin.
# Ojo: bootstrap CAMBIA la contraseña. Usa la de keystone_admin_password en passwords.yml
docker exec -it keystone_api keystone-manage bootstrap --bootstrap-password '<keystone_admin_password>'
```

### Error: "EndpointNotFound: publicURL endpoint not found"

**Síntoma**:
Servicios no pueden encontrar endpoints de otros servicios.

**Diagnóstico**:

```bash
# Listar endpoints
openstack endpoint list

# Verificar catalog
openstack catalog list
```

**Soluciones**:

```bash
# Recrear endpoints
kolla-ansible deploy -i /etc/kolla/multinode --tags keystone

# Verificar configuración de VIP
grep kolla_internal_vip_address /etc/kolla/globals.yml
```

## 🖥️ Problemas de Nova (Compute)

### Error: "No valid host was found"

**Síntoma**:
```bash
$ openstack server create ...
No valid host was found. There are not enough hosts available.
```

**Diagnóstico**:

```bash
# Verificar hypervisors
openstack hypervisor list
openstack hypervisor show <id>

# Verificar recursos disponibles
openstack hypervisor stats show   # retirado en la microversión 2.88 de Nova; en releases recientes usa openstack resource provider usage show

# Verificar estado de compute services
openstack compute service list

# Logs del scheduler
grep -i "no valid host" /var/log/kolla/nova/nova-scheduler.log
```

**Causas comunes**:

1. **Recursos insuficientes**:
```bash
# Ver recursos
openstack hypervisor stats show   # retirado en la microversión 2.88 de Nova; en releases recientes usa openstack resource provider usage show

# Solución: Añadir más computes o limpiar instancias
```

2. **Compute service DOWN**:
```bash
# Ver servicios
openstack compute service list

# Solución: Reiniciar servicio
# En compute01:
docker restart nova_compute
```

3. **Filtros de placement demasiado restrictivos**:
```bash
# Ver filtros activos
docker exec nova_scheduler grep enabled_filters /etc/nova/nova.conf

# Deshabilitar filtros temporalmente (solo para debug)
# Editar /etc/kolla/config/nova/nova-scheduler.conf:
```
```ini
[filter_scheduler]
enabled_filters = AvailabilityZoneFilter,ComputeFilter
```

```bash
# Reconfigura
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova
```

### Error: Instancia en estado ERROR

**Síntoma**:
```text
$ openstack server list
+--------------------------------------+------+--------+------------------+
| ID                                   | Name | Status | Networks         |
+--------------------------------------+------+--------+------------------+
| 123...                               | vm1  | ERROR  | N/A (Network...) |
+--------------------------------------+------+--------+------------------+
```

**Diagnóstico**:

```bash
# Ver detalles del error
openstack server show <server-id>

# Ver logs de nova-compute
grep <server-id> /var/log/kolla/nova/nova-compute.log

# Ver fault message
openstack server show <server-id> -f value -c fault
```

**Soluciones según el error**:

1. **"Insufficient memory"**:
```ini
# Ajustar sobresuscripción en /etc/kolla/config/nova/nova-compute.conf
[DEFAULT]
# Permitir 2x sobresuscripción
ram_allocation_ratio = 2.0
cpu_allocation_ratio = 4.0
```

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova
```

2. **"Volume attachment failed"**:
```bash
# Verificar cinder
openstack volume list
tail -n 100 /var/log/kolla/cinder/cinder-volume.log
```

### Problema: Consola VNC no funciona

**Síntoma**:
No se puede acceder a la consola de la instancia desde Horizon.

**Diagnóstico**:

```bash
# Obtener URL de consola
openstack console url show <server-id>

# Verificar novncproxy
docker ps | grep novncproxy
tail -n 100 /var/log/kolla/nova/nova-novncproxy.log

# Verificar configuración
docker exec nova_compute grep -A5 "\[vnc\]" /etc/nova/nova.conf
```

**Soluciones**:

```ini
# Verificar que novncproxy_base_url sea accesible
# En /etc/kolla/config/nova.conf (override de Kolla que se fusiona con nova.conf):
[vnc]
novncproxy_base_url = http://192.168.100.100:6080/vnc_auto.html
```

```bash
# Reconfigura
kolla-ansible reconfigure -i /etc/kolla/multinode --tags nova

# Verificar firewall
sudo ufw allow 6080/tcp
```

## 🌐 Problemas de Neutron (Networking)

### Error: "Network is not available"

**Síntoma**:
No se pueden crear instancias en una red.

**Diagnóstico**:

```bash
# Ver estado de red
openstack network show <network-id>

# Ver agents
openstack network agent list

# Verificar DHCP agent
tail -n 100 /var/log/kolla/neutron/neutron-dhcp-agent.log

# Verificar L3 agent
tail -n 100 /var/log/kolla/neutron/neutron-l3-agent.log
```

**Soluciones**:

```bash
# 1. Reiniciar agents
docker restart neutron_dhcp_agent
docker restart neutron_l3_agent
docker restart neutron_openvswitch_agent

# 2. Recrear ports DHCP
openstack network agent remove network --dhcp <dhcp-agent-id> <network-id>
openstack network agent add network --dhcp <dhcp-agent-id> <network-id>

# 3. Verificar configuración de red externa
openstack network show public1 --fit-width
# Debe tener: router:external=True
```

### Problema: Instancias sin IP (DHCP)

**Síntoma**:
Instancia creada pero sin IP asignada.

**Diagnóstico**:

```bash
# Ver ports
openstack port list --server <server-id>

# Ver logs DHCP
grep <port-id> /var/log/kolla/neutron/neutron-dhcp-agent.log

# Verificar namespace de red
sudo ip netns
sudo ip netns exec qdhcp-<network-id> ip addr
```

**Soluciones**:

```bash
# 1. Reiniciar DHCP agent
docker restart neutron_dhcp_agent

# 2. Revisar el enlace del port (binding_failed apunta al agente L2 del compute)
# No borres el port de una instancia: pierde la IP y reiniciar no lo vuelve a crear
openstack port show <port-id> -c binding_vif_type -c status

# 3. Verificar subnet
openstack subnet show <subnet-id>
# enable_dhcp debe ser True
```

### Problema: Sin conectividad externa (Floating IPs)

**Síntoma**:
Floating IP asignada pero sin conectividad.

**Diagnóstico**:

```bash
# Verificar router
openstack router show <router-id>

# Verificar gateway
openstack router show <router-id> -f value -c external_gateway_info

# Verificar NAT en namespace
sudo ip netns exec qrouter-<router-id> iptables -t nat -L

# Traceroute desde instancia
```

**Soluciones**:

```bash
# 1. Verificar gateway externo
openstack router set <router-id> --external-gateway public1

# 2. Verificar security groups
openstack security group rule list default

# Añadir regla ICMP si falta:
openstack security group rule create \
  --protocol icmp \
  --ingress \
  default

# 3. Verificar physical bridge
# En network node:
sudo ovs-vsctl show
# br-ex debe tener interface externa
```

### Error: "External network <uuid> is not reachable from subnet <uuid>"

**Solución**:

```bash
# Configurar router correctamente
openstack router set <router-id> \
  --external-gateway <external-network-id> \
  --fixed-ip subnet=<external-subnet-id>,ip-address=192.168.100.10
```

## 💾 Problemas de Cinder (Volúmenes)

### Error: "Volume backend unavailable"

**Síntoma**:
```text
$ openstack volume create --size 10 test
Volume backend unavailable (HTTP 500)
```

**Diagnóstico**:

```bash
# Ver servicios Cinder
openstack volume service list

# Ver logs
tail -n 100 /var/log/kolla/cinder/cinder-volume.log
tail -n 100 /var/log/kolla/cinder/cinder-scheduler.log

# Verificar backend
docker exec cinder_volume cinder-manage service list
```

**Soluciones según backend**:

#### Ceph RBD:

```bash
# Verificar conectividad a Ceph
docker exec cinder_volume ceph -s --id cinder

# Verificar keyring
docker exec cinder_volume cat /etc/ceph/ceph.client.cinder.keyring

# Verificar pool
docker exec cinder_volume rbd ls volumes

# Reiniciar servicio
docker restart cinder_volume
```

#### LVM:

```bash
# Verificar volume group
sudo vgs
sudo lvs

# Verificar espacio
sudo vgs cinder-volumes

# Extender VG si es necesario. /dev/sdb debe ser un disco vacío: compruébalo con lsblk -f
lsblk -f /dev/sdb
sudo vgextend cinder-volumes /dev/sdb
```

### Problema: Volumen stuck en "attaching"

**Síntoma**:
Volumen no se adjunta a la instancia.

**Diagnóstico**:

```bash
# Ver estado
openstack volume show <volume-id>

# Ver conexiones
openstack volume show <volume-id> -c attachments

# Logs de nova-compute
grep <volume-id> /var/log/kolla/nova/nova-compute.log
```

**Soluciones**:

```bash
# 1. Detach forzado. --detached y --state solo cambian la base de datos, no desconectan nada:
# comprueba antes que el volumen no está en uso en el compute
openstack volume set --detached <volume-id>

# 2. Reset state
openstack volume set --state available <volume-id>

# 3. Reiniciar servicios
docker restart cinder_volume nova_compute

# 4. Si usa Ceph, verificar rbd
rbd ls volumes
rbd status volumes/volume-<uuid>
```

## 🖼️ Problemas de Glance (Imágenes)

### Error: "Image upload failed"

**Síntoma**:
No se pueden subir imágenes.

**Diagnóstico**:

```bash
# Ver logs
tail -n 100 /var/log/kolla/glance/glance-api.log

# Verificar espacio en disco
df -h

# Si usa Ceph
docker exec glance_api rbd ls images
```

**Soluciones**:

```bash
# 1. Verificar backend
docker exec glance_api grep -A10 "\[glance_store\]" /etc/glance/glance-api.conf

# 2. Revisar qué imágenes hay antes de liberar espacio
openstack image list --long

# 3. Si usa Ceph, verificar permisos
ceph auth get client.glance
```

### Problema: Imagen corrupta

**Síntoma**:
Instancias fallan al arrancar desde una imagen.

**Diagnóstico**:

```bash
# Verificar checksum
openstack image show <image-id> -c checksum

# Descargar y verificar
openstack image save --file /tmp/test.img <image-id>
md5sum /tmp/test.img

# Si usa Ceph
rbd export images/<image-uuid> /tmp/test-from-ceph.img
md5sum /tmp/test-from-ceph.img
```

**Soluciones**:

```bash
# Re-upload de imagen
openstack image create \
  --file /path/to/image.qcow2 \
  --disk-format qcow2 \
  --container-format bare \
  --public \
  --property hw_disk_bus=scsi \
  --property hw_scsi_model=virtio-scsi \
  new-image-name

# Borra la vieja solo cuando la nueva esté en estado active
openstack image delete <image-id>
```

## 🔥 Problemas de Heat (Orchestration)

### Error: "Resource CREATE failed"

**Diagnóstico**:

```bash
# Ver detalles del stack
openstack stack show <stack-name>

# Ver recursos
openstack stack resource list <stack-name>

# Ver eventos
openstack stack event list <stack-name>

# Ver logs
tail -n 100 /var/log/kolla/heat/heat-engine.log
```

**Solución**:

```bash
# Ver template
openstack stack template show <stack-name> > /tmp/template.yaml

# Validar sintaxis
openstack orchestration template validate -t /tmp/template.yaml

# Primero, actualizar el stack con la plantilla corregida
openstack stack update -t /tmp/template-fixed.yaml <stack-name>

# Recrearlo destruye TODOS sus recursos, volúmenes y datos incluidos
# Saca copia antes: openstack stack resource list <stack-name>
openstack stack delete <stack-name>
openstack stack create -t /tmp/template-fixed.yaml new-stack
```

## 🔧 Herramientas de Diagnóstico

### Script de Health Check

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

### Script de Limpieza

```bash
#!/bin/bash
# cleanup-stale-resources.sh

echo "Limpiando recursos huérfanos..."

# Listar ports sin dispositivo (columna Device Owner vacía). No se borran solos:
# puede haber VIPs o ports creados a propósito. Revisa cada uno
for port in $(openstack port list --long -f value -c ID -c "Device Owner" | awk 'NF==1 {print $1}'); do
  openstack port show $port -c id -c name -c fixed_ips
done

# Eliminar routers sin gateway
for router in $(openstack router list -f value -c ID); do
  gw=$(openstack router show $router -f value -c external_gateway_info)
  if [ "$gw" == "None" ]; then
    echo "Router $router sin gateway"
  fi
done

# Eliminar imágenes en estado 'queued' antiguas
openstack image list --property status=queued --sort created_at:asc
```

## 📊 Logs Importantes

### Ubicaciones de Logs

```text
# Logs de Kolla (en cada nodo)
/var/log/kolla/<servicio>/

# Logs de contenedores
docker logs <contenedor>

# Logs del sistema
journalctl -u docker
/var/log/syslog
/var/log/messages
```

### Niveles de Debug

Editar `/etc/kolla/config/<servicio>/<servicio>.conf`:

```ini
[DEFAULT]
debug = True
log_date_format = %Y-%m-%d %H:%M:%S
```

Reconfigure:

```bash
kolla-ansible reconfigure -i /etc/kolla/multinode --tags <servicio>
```

## 📚 Referencias

- [OpenStack Operations Guide](https://docs.openstack.org/operations-guide/)
- [Kolla-Ansible Troubleshooting](https://docs.openstack.org/kolla-ansible/latest/user/troubleshooting.html)
- [OpenStack Logging](https://docs.openstack.org/oslo.log/latest/)
- [Kolla Ansible: configuración avanzada (overrides)](https://docs.openstack.org/kolla-ansible/latest/admin/advanced-configuration.html)
- [Kolla Ansible: Nova (consolas)](https://docs.openstack.org/kolla-ansible/latest/reference/compute/nova-guide.html)
- [Nova: referencia de configuración](https://docs.openstack.org/nova/latest/configuration/config.html)
- [OpenStack CLI: port](https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/port.html)
- [OpenStack CLI: volume](https://docs.openstack.org/python-openstackclient/latest/cli/command-objects/volume.html)
- [Heat: orchestration template validate](https://docs.openstack.org/python-heatclient/latest/cli/orchestration.html)

## 🎓 Próximos Pasos

1. **Monitorización proactiva**: Ver [Day-2 Operations](day2.md)
2. **Ceph troubleshooting**: Ver [Troubleshooting Ceph](../storage/ceph/troubleshooting_ceph.md)

---

!!! tip "Regla de Oro"
    Lee los logs en `/var/log/kolla/<servicio>/` antes de reiniciar nada. `docker logs` suele salir vacío en Kolla.

!!! warning "Datos de Producción"
    Nunca ejecutes comandos destructivos (delete, reset-state) sin backup previo.
