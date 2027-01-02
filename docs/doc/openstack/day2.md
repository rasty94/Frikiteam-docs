---
title: "Operaciones día 2 en OpenStack: mantenimiento y gestión en producción"
tags: ['openstack', 'monitoring', 'backups']
description: "Operación diaria de un clúster OpenStack en producción: actualizaciones, copias de seguridad, monitorización, planificación de capacidad y respuesta a incidentes."
keywords: OpenStack, Day-2, operations, maintenance, upgrades, backups, monitoring, capacity planning, production, ops
updated: 2027-01-02
difficulty: intermediate
estimated_time: 41 min
category: Cloud Computing
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conocimientos básicos de DevOps"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# OpenStack — Day-2 Operations

## 🎯 Introducción

Day-2 Operations se refiere a todas las tareas operacionales después del despliegue inicial de OpenStack. Esta guía cubre:

- ✅ Upgrades y actualizaciones
- ✅ Backups y disaster recovery
- ✅ Monitorización y alerting
- ✅ Capacity planning
- ✅ Troubleshooting recurrente
- ✅ Gestión de seguridad
- ✅ Optimización de performance

## 📅 Calendario de Mantenimiento Recomendado

### Tareas Diarias

```bash
# Health check automático (vía cron)
0 9 * * * /usr/local/bin/openstack-health-check.sh

# Verificar servicios críticos
openstack compute service list
openstack network agent list
openstack volume service list

# Revisar logs de errores
# En Kolla van a ficheros, no a stdout: docker logs suele salir vacío
grep -i error /var/log/kolla/nova/nova-compute.log | tail -n 50
grep -i error /var/log/kolla/neutron/neutron-openvswitch-agent.log | tail -n 50
```

### Tareas Semanales

```bash
# Revisar instancias en ERROR antes de borrar nada
openstack server list --all-projects --status ERROR --long
# Borra una a una, tras mirar la causa: openstack server delete <ID>

# Limpiar snapshots antiguos (>30 días)
# Script personalizado según política

# Verificar backups
ls -lh /backups/openstack/ | tail -10

# Revisar uso de recursos
openstack hypervisor stats show   # retirado en la microversión 2.88 de Nova; en releases recientes usa openstack resource provider usage show
ceph df  # Si se usa Ceph
```

### Tareas Mensuales

```bash
# Actualizar imágenes base
# Descargar nuevas versiones de Ubuntu, CentOS, etc.
# Subir a Glance y marcar antiguas como deprecated

# Review de capacity
# Ver trends en Grafana
# Planificar expansión si es necesario

# Security updates
apt update && apt upgrade  # En todos los nodos
# Reconfigura OpenStack si hay cambios
kolla-ansible -i /etc/kolla/multinode reconfigure
```

### Tareas Trimestrales

```bash
# Upgrades de OpenStack (según release cadence)
# Ver sección de Upgrades más abajo

# Disaster recovery drill
# Restaurar backups en entorno de test

# Revisión de seguridad
# Auditar usuarios, roles, security groups
# Verificar compliance
```

## 🔄 Upgrades de OpenStack

### Estrategia de Upgrade

OpenStack publica una release cada 6 meses; las SLURP (una de cada dos, cada ~1 año) permiten saltar la intermedia:

```
2024.1 Caracal (SLURP) → 2025.1 Epoxy (SLURP) → 2026.1 Gazpacho (SLURP)  # no-SLURP: 2024.2, 2025.2, 2026.2
```

**Recomendación**: de SLURP a SLURP (saltando la intermedia) o release a release; no saltes más. Comprueba las rutas soportadas en las release notes

### Pre-Upgrade Checklist

```bash
# 1. Verificar release actual
kolla-ansible --version
openstack --version

# 2. Backup completo (ver sección Backups)
./backup-openstack.sh

# 3. Verificar salud del clúster
kolla-ansible -i /etc/kolla/multinode prechecks

# 4. Revisar release notes
# https://releases.openstack.org/

# 5. Preparar ventana de mantenimiento
# Comunicar a usuarios, agendar downtime

# 6. Verificar compatibilidad de Kolla images
# https://quay.io/repository/openstack.kolla/
```

### Proceso de Upgrade (Kolla-Ansible)

```bash
# 1. Actualizar Kolla-Ansible
pip install --upgrade git+https://opendev.org/openstack/kolla-ansible@stable/<release destino>

# 2. Actualizar dependencias Ansible
kolla-ansible install-deps

# 3. Añadir las contraseñas de los servicios nuevos sin perder las actuales
cp /etc/kolla/passwords.yml passwords.yml.old
cp ~/kolla-venv/share/kolla-ansible/etc_examples/kolla/passwords.yml passwords.yml.new
kolla-genpwd -p passwords.yml.new
kolla-mergepwd --old passwords.yml.old --new passwords.yml.new --final /etc/kolla/passwords.yml

# 4. Merge configuración
# Comparar /etc/kolla/globals.yml con nuevo template
diff /etc/kolla/globals.yml \
  ~/kolla-venv/share/kolla-ansible/etc_examples/kolla/globals.yml

# 5. Pull nuevas imágenes
kolla-ansible -i /etc/kolla/multinode pull

# 6. Prechecks
kolla-ansible -i /etc/kolla/multinode prechecks

# 7. Upgrade (sin downtime en HA)
kolla-ansible -i /etc/kolla/multinode upgrade

# 8. Post-upgrade checks
openstack service list
openstack compute service list
openstack network agent list

# 9. Lanzar instancia de prueba
openstack server create --flavor m1.small --image cirros test-upgrade
```

### Rollback Strategy

```bash
# Si el upgrade falla: Kolla-Ansible no documenta downgrades y la base de datos ya
# está migrada. Se vuelve a la versión anterior con la copia hecha antes de subir

# 1. Detener los servicios
kolla-ansible -i /etc/kolla/multinode stop --yes-i-really-really-mean-it

# 2. Reinstalar el Kolla-Ansible anterior y recuperar globals.yml, inventario y passwords.yml
pip install --upgrade git+https://opendev.org/openstack/kolla-ansible@stable/<release anterior>
kolla-ansible install-deps

# 3. Restaurar la base de datos ANTES de arrancar los servicios antiguos
# Ver sección de Backups (Mariabackup)

# 4. Desplegar la versión anterior
kolla-ansible -i /etc/kolla/multinode pull
kolla-ansible -i /etc/kolla/multinode deploy

# 5. Verificar funcionamiento
openstack server list
```

## 💾 Backups

### Qué respaldar

| Componente | Qué Respaldar | Frecuencia | Retención |
|------------|---------------|------------|-----------|
| **MariaDB** | Todas las bases de datos | Diario | 30 días |
| **Config Files** | /etc/kolla | Cambios | 90 días |
| **Glance Images** | Images pool (Ceph) o /var/lib/glance | Semanal | 60 días |
| **Cinder Volumes** | Volúmenes críticos | Según SLA | Según SLA |
| **Keystone** | Dump de usuarios/roles | Semanal | 90 días |

!!! tip "Lo que trae Kolla-Ansible"
    La vía integrada es [Mariabackup](https://docs.openstack.org/kolla-ansible/latest/admin/mariadb-backup-and-restore.html): `enable_mariabackup: true`, `reconfigure -t mariadb` y `kolla-ansible mariadb-backup -i <inventario>`. Deja la copia en el volumen `mariadb_backup` de un nodo: sácala de ahí. El script siguiente es una alternativa con volcados lógicos.

### Script de Backup de MariaDB

```bash
#!/bin/bash
# /usr/local/bin/backup-openstack-dbs.sh
# Si falla un volcado, el script para aquí y no llega a borrar las copias antiguas
set -euo pipefail

BACKUP_DIR="/backups/openstack/mariadb"
DATE=$(date +%Y%m%d_%H%M%S)
RETENTION_DAYS=30

mkdir -p $BACKUP_DIR

# Obtener password de MariaDB
# Ancla ^: el fichero tiene decenas de claves acabadas en database_password
DB_PASSWORD=$(awk '/^database_password:/ {print $2}' /etc/kolla/passwords.yml)

# Backup de cada base de datos
for db in keystone placement glance nova nova_api nova_cell0 neutron cinder heat; do
  echo "Backing up $db..."
  docker exec mariadb mariadb-dump \
    -uroot -p"$DB_PASSWORD" \
    --single-transaction \
    --routines \
    --triggers \
    $db | gzip > $BACKUP_DIR/${db}_${DATE}.sql.gz
done

# Backup completo (alternativa)
docker exec mariadb mariadb-dump \
  -uroot -p"$DB_PASSWORD" \
  --all-databases \
  --single-transaction \
  --routines \
  --triggers | gzip > $BACKUP_DIR/all_databases_${DATE}.sql.gz

# Limpieza de backups antiguos
find $BACKUP_DIR -name "*.sql.gz" -mtime +$RETENTION_DAYS -delete

echo "Backup completed: $BACKUP_DIR"
ls -lh $BACKUP_DIR | tail -5
```

### Restauración de MariaDB

```bash
#!/bin/bash
# restore-openstack-db.sh
set -euo pipefail

BACKUP_FILE="/backups/openstack/mariadb/keystone_20260125_100000.sql.gz"
DB_NAME="keystone"
# Ancla ^: el fichero tiene decenas de claves acabadas en database_password
DB_PASSWORD=$(awk '/^database_password:/ {print $2}' /etc/kolla/passwords.yml)

# Detener servicios que usan esta DB
kolla-ansible -i /etc/kolla/multinode stop --tags keystone --yes-i-really-really-mean-it

# Restaurar
zcat $BACKUP_FILE | docker exec -i mariadb mariadb -uroot -p"$DB_PASSWORD" $DB_NAME

# Reiniciar servicios
kolla-ansible -i /etc/kolla/multinode deploy --tags keystone

# Verificar
openstack user list
```

### Backup de Ceph (si se usa)

```bash
# Snapshot de cada imagen (vive en el mismo clúster: no es una copia)
rbd snap create images/<image-name>@backup-$(date +%Y%m%d)
rbd snap create volumes/<volume-name>@backup-$(date +%Y%m%d)

# Primera vez: copia completa fuera del clúster
rbd export images/<image-name>@backup-$(date +%Y%m%d) /backups/ceph/image-$(date +%Y%m%d).raw

# Después, solo los cambios desde el snapshot anterior
rbd export-diff --from-snap backup-<fecha-anterior> images/<image-name>@backup-$(date +%Y%m%d) /backups/ceph/image-diff-$(date +%Y%m%d).diff

# Automatizar con cron
0 2 * * * /usr/local/bin/backup-ceph-pools.sh
```

### Disaster Recovery Plan

```markdown
## DR Procedure (RTO: 4 hours, RPO: 24 hours)

1. **Preparar infraestructura de reemplazo** (1h)
   - Provisionar hardware/VMs
   - Configurar red básica

2. **Restaurar controladores** (1.5h)
   - Deploy Kolla-Ansible fresh
   - Restaurar /etc/kolla
   - Restaurar MariaDB desde backup

3. **Restaurar Compute nodes** (30min)
   - Deploy nova-compute
   - Sincronizar con DB

4. **Restaurar Storage** (30min)
   - Restaurar Ceph cluster o
   - Montar backends de storage

5. **Verificación** (30min)
   - Lanzar instancias de prueba
   - Verificar acceso a volúmenes/imágenes
   - Probar conectividad
```

## 📊 Monitorización y Alerting

### Stack de Monitorización

```yaml
Prometheus:  # Métricas
  - OpenStack Exporter
  - Ceph Exporter (MGR module)
  - Node Exporter (hardware)
  - cAdvisor (contenedores)
  
Grafana:  # Visualización
  - Dashboards pre-configurados por Kolla
  - Custom dashboards

OpenSearch + OpenSearch Dashboards:  # Logs centralizados
  - Logs de todos los servicios OpenStack
  - Correlación de eventos

Alertmanager:  # Alertas
  - PagerDuty/Slack/Email
  - Escalation policies
```

### Métricas Clave a Monitorizar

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

### Alertas Críticas (Ejemplos)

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

### Cálculo de Capacidad

```python
# capacity_calculator.py

def calculate_capacity(current_vms, growth_rate_monthly, months):
    """
    Calcula capacidad futura necesaria
    
    Args:
        current_vms: VMs actuales
        growth_rate_monthly: % de crecimiento mensual (ej: 10 = 10%)
        months: Meses a proyectar
    """
    future_vms = current_vms * ((1 + growth_rate_monthly/100) ** months)
    
    # Asumiendo promedio de 4 vCPUs y 8GB RAM por VM
    vcpus_needed = future_vms * 4
    ram_gb_needed = future_vms * 8
    
    # Con 1.5x overcommit CPU, 1.2x RAM
    physical_cores = vcpus_needed / 1.5
    physical_ram_gb = ram_gb_needed / 1.2
    
    print(f"Proyección a {months} meses:")
    print(f"  VMs estimadas: {int(future_vms)}")
    print(f"  vCPUs needed: {int(vcpus_needed)}")
    print(f"  Physical cores: {int(physical_cores)}")
    print(f"  Physical RAM: {int(physical_ram_gb)} GB")
    print(f"  Servers needed (32c, 256GB): {int(physical_ram_gb / 256) + 1}")

# Ejemplo
calculate_capacity(current_vms=500, growth_rate_monthly=5, months=12)
```

### Monitorizar Trends

```text
# Query Prometheus para ver trends de uso
# Growth de instancias (últimos 30 días)
delta(openstack_nova_running_vms[30d])

# Utilización promedio de hypervisors
avg(openstack_nova_vcpus_used / openstack_nova_vcpus_available) * 100

# Proyección de capacidad (ejemplo con Grafana)
# Ver cuando se alcanzará 80% de utilización
```

### Cuándo Escalar

| Métrica | Threshold para Expansión |
|---------|--------------------------|
| CPU Hypervisor | >70% promedio sostenido |
| RAM Hypervisor | >80% promedio sostenido |
| Disk Storage | >75% usado |
| Ceph OSDs | >70% usado (any OSD) |
| Network bandwidth | >60% pico sostenido |
| Failed spawns | >5% de intentos |

## 🔒 Gestión de Seguridad

### Security Hardening Post-Deployment

```bash
# 1. Habilitar TLS para todas las APIs
# Ver guía de deployment

# 2. Rotar contraseñas: no todas se cambian con un reconfigure
# database_password y rabbitmq_password piden pasos manuales antes; sin ellos rompes el clúster
# https://docs.openstack.org/kolla-ansible/latest/admin/password-rotation.html

# 3. Auditar usuarios inactivos
openstack user list --long
# Deshabilitar usuarios >90 días inactivos
openstack user set --disable <user-id>

# 4. Revisar security groups permisivos
openstack security group list --all-projects
openstack security group rule list default
# Eliminar reglas 0.0.0.0/0 innecesarias

# 5. Habilitar audit logging
```
```ini
# Keystone emite notificaciones CADF propias; en /etc/kolla/config/keystone/keystone.conf:
[oslo_messaging_notifications]
driver = log
```

```bash
kolla-ansible -i /etc/kolla/multinode reconfigure --tags keystone
```

### Gestión de Parches

```bash
# Automatizar con Ansible
# Crear playbook patch-openstack.yml:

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

# Ejecutar en rolling fashion (un nodo a la vez). El playbook reinicia el nodo:
# vacíalo ANTES (ver "Drenar Compute Node")
ansible-playbook -i inventory patch-openstack.yml --limit compute01
# Esperar a que vuelva, rehabilitar el servicio y repetir para cada compute
```

## 🚨 Incident Response

### Procedure para Outage Crítico

```markdown
## Incident Response Runbook

### Severity 1: Servicio Principal Caído (RTO: 1 hour)

1. **Detección** (0-5 min)
   - Alerta de monitorización
   - Verificar scope: `openstack service list`

2. **Comunicación** (5-10 min)
   - Notificar a stakeholders
   - Actualizar status page

3. **Diagnóstico** (10-20 min)
   - `docker ps -a` - Ver contenedores down
   - `tail /var/log/kolla/<servicio>/*.log` - Identificar causa raíz
   - `ceph -s` si es storage issue

4. **Mitigación** (20-40 min)
   - Restart servicios: `docker restart <servicio>`
   - Failover to standby (si está en HA)
   - Rollback si upgrade reciente

5. **Resolución** (40-60 min)
   - Fix permanente
   - Verificar funcionalidad end-to-end
   - Launch test instance

6. **Post-Mortem** (después del incidente)
   - Root cause analysis
   - Prevenir recurrencia
   - Actualizar runbooks
```

### Logs de Auditoría

```ini
# Auditoría CADF de Keystone (no existe una sección [audit] en keystone.conf)
# /etc/kolla/config/keystone/keystone.conf
[DEFAULT]
notification_format = cadf
[oslo_messaging_notifications]
driver = log

# Ver auditoría
# Con driver = log los eventos van al log de Keystone:
# grep 'identity\.' /var/log/kolla/keystone/*.log

# Ejemplo de eventos a auditar:
# - Creación/eliminación de usuarios
# - Cambios de roles
# - Accesos fallidos
# - Modificación de quotas
```

## 🎓 Runbooks de Operaciones Comunes

### Agregar Nuevo Compute Node

```bash
# 1. Preparar hardware y OS
# 2. Configurar networking (ver guía de deployment)
# 3. Añadir al inventario
vim /etc/kolla/multinode
# Añadir compute03 en [compute]

# 4. Deploy solo en nuevo nodo
kolla-ansible bootstrap-servers -i /etc/kolla/multinode --limit compute03
kolla-ansible pull -i /etc/kolla/multinode --limit compute03
kolla-ansible -i /etc/kolla/multinode deploy --limit compute03

# 5. Verificar
openstack hypervisor list
```

### Drenar Compute Node (Mantenimiento)

```bash
# 1. Deshabilitar scheduling
openstack compute service set --disable compute01 nova-compute \
  --disable-reason "Mantenimiento programado"

# 2. Migrar instancias
# Listar instancias en el host
openstack server list --all-projects --host compute01

# Migrar cada una en caliente (todas, no solo las de tu proyecto)
for vm in $(openstack server list --all-projects --host compute01 -f value -c ID); do
  openstack server migrate --live-migration $vm --wait
done

# 3. Verificar que no queden VMs (las apagadas van con migración en frío y "openstack server migration confirm")
openstack server list --all-projects --host compute01

# 4. Proceder con mantenimiento
# Reiniciar, patch, etc.

# 5. Rehabilitar
openstack compute service set --enable compute01 nova-compute
```

### Limpiar Recursos Huérfanos

```bash
#!/bin/bash
# cleanup-orphaned-resources.sh
# Solo lista. Un puerto suelto puede ser una VIP y una floating IP sin usar, una reservada.

echo "1. Puertos:"
openstack port list --long

echo "2. Volúmenes en ERROR:"
openstack volume list --all-projects --status error

echo "3. Floating IPs sin asignar:"
openstack floating ip list --status DOWN
# Borra a mano, una a una, lo que confirmes que sobra
```

## 📚 Referencias

- [OpenStack Operations Guide](https://docs.openstack.org/operations-guide/)
- [Kolla-Ansible Operations](https://docs.openstack.org/kolla-ansible/latest/user/operating-kolla.html)
- [Kolla-Ansible Upgrade](https://docs.openstack.org/kolla-ansible/latest/user/operating-kolla.html)

---

!!! success "Operaciones Day-2 Implementadas"
    Con estas prácticas, tu cloud OpenStack estará listo para producción a largo plazo.

!!! tip "Automatización"
    Automatiza todo lo posible con Ansible, scripts y monitorización proactiva.
- [Keystone: notificaciones de eventos (CADF)](https://docs.openstack.org/keystone/latest/admin/event_notifications.html)
- [OpenStack Guide: Complete Cloud Platform Overview](openstack_base.md)
- [Resolución de problemas en OpenStack: fallos frecuentes y soluciones](troubleshooting_openstack.md)
- [Despliegue de OpenStack con Kolla-Ansible: guía de producción](kolla_deployment.md)
