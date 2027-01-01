---
title: "Storage para bases de datos: PostgreSQL + Ceph"
description: "Cómo configurar PostgreSQL sobre Ceph RBD: arquitectura, ajuste de I/O, replicación y puntos críticos de latencia para bases de datos."
tags: ['storage', 'ceph', 'databases', 'performance']
updated: 2027-01-01
difficulty: advanced
estimated_time: 21 min
category: Almacenamiento
status: published
last_reviewed: 2026-12-26
prerequisites: ["Conocimientos básicos de DevOps"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Storage para bases de datos: PostgreSQL + Ceph

Montar PostgreSQL sobre almacenamiento distribuido como Ceph RBD da replicación automática y flexibilidad, pero si lo dejas con los valores por defecto la latencia de escritura (`fsync` y WAL) puede estrangular la base de datos. Aquí vemos cómo diseñar la arquitectura, ajustar Ceph y PostgreSQL y evitar los cuellos de botella habituales.

## 🏗️ Arquitectura

### Componentes principales

```mermaid
graph TD
    A[PostgreSQL] --> B[RBD Block Device]
    B --> C[Ceph Cluster]
    C --> D[OSD Nodes]
    C --> E[Monitor Nodes]
    C --> F[Manager Nodes]

    G[Cliente] --> A
```

**Beneficios de esta combinación:**
- ✅ **Escalabilidad**: Storage ilimitado prácticamente
- ✅ **HA**: Replicación automática de datos
- ✅ **Rendimiento**: RBD optimizado para bases de datos
- ✅ **Backup**: Snapshots consistentes
- ✅ **Recuperación**: RTO/RPO mínimos

## 📋 Prerrequisitos

### Cluster Ceph
```bash
# Verificar estado del cluster
ceph status
ceph health

# Verificar pools disponibles
ceph osd pool ls
```

### Nodo PostgreSQL
```bash
# Instalar herramientas Ceph
sudo apt update
sudo apt install ceph-common

# En el nodo de administración de Ceph: usuario solo para RBD, sin la clave admin
ceph auth get-or-create client.postgres mon 'profile rbd' \
  osd 'profile rbd pool=pg_data, profile rbd pool=pg_backup' \
  mgr 'profile rbd' \
  -o ceph.client.postgres.keyring

# Copiar configuración y clave al nodo PostgreSQL
sudo scp ceph-admin:/etc/ceph/ceph.conf /etc/ceph/
sudo scp ceph-admin:ceph.client.postgres.keyring /etc/ceph/

# En este nodo, los comandos rbd usan ese usuario
export CEPH_ARGS="--id postgres"
```

## 🚀 Configuración paso a paso

### 1. Crear pool optimizado para RBD
```bash
# Pool para datos PostgreSQL (incluido el WAL)
ceph osd pool create pg_data 128 128
ceph osd pool set pg_data size 3
ceph osd pool set pg_data min_size 2
rbd pool init pg_data

# Pool para backups
ceph osd pool create pg_backup 128 128
rbd pool init pg_backup
```

!!! warning "Datos y WAL, en la misma imagen"
    Un snapshot de RBD es atómico dentro de una imagen. Si separas `pg_wal` en otra, dos snapshots sueltos no forman una copia recuperable. [Documentación de PostgreSQL](https://www.postgresql.org/docs/current/backup-file.html).

### 2. Crear la imagen RBD
```bash
# Imagen para datos y WAL (100GB)
rbd create pg_data/postgres_data --size 100G

# Verificar creación
rbd ls pg_data
rbd info pg_data/postgres_data
```

### 3. Mapear y formatear RBD
```bash
# Mapear el dispositivo
sudo rbd map pg_data/postgres_data --id postgres

# Verificar mapeo
rbd showmapped

# Formatear con XFS (recomendado para PostgreSQL)
sudo mkfs.xfs /dev/rbd/pg_data/postgres_data

# Montar
sudo mkdir -p /var/lib/postgresql/data
sudo mount /dev/rbd/pg_data/postgres_data /var/lib/postgresql/data
```

### 4. Instalar y configurar PostgreSQL
```bash
# Instalar PostgreSQL
sudo apt install postgresql postgresql-contrib

# Detener servicio
sudo systemctl stop postgresql

# Inicializar el cluster dentro del volumen (cambia 17 por tu versión)
sudo chown postgres:postgres /var/lib/postgresql/data
sudo -u postgres /usr/lib/postgresql/17/bin/initdb -D /var/lib/postgresql/data/pgdata
```

### 5. Configuración de PostgreSQL para Ceph
```bash
# Archivo: /etc/postgresql/17/main/postgresql.conf
sudo tee /etc/postgresql/17/main/postgresql.conf > /dev/null <<EOF
# Configuración optimizada para Ceph RBD
data_directory = '/var/lib/postgresql/data/pgdata'
hba_file = '/etc/postgresql/17/main/pg_hba.conf'
ident_file = '/etc/postgresql/17/main/pg_ident.conf'

# Memoria
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB
maintenance_work_mem = 64MB

# WAL
wal_level = replica
wal_buffers = 16MB
wal_writer_delay = 200ms
wal_writer_flush_after = 1MB

# Checkpointing
checkpoint_completion_target = 0.9
checkpoint_timeout = 15min
max_wal_size = 2GB
min_wal_size = 80MB

# Logging
log_line_prefix = '%t [%p]: [%l-1] user=%u,db=%d,app=%a,client=%h '
log_statement = 'ddl'
log_duration = on
log_lock_waits = on

# Replication (si aplica)
max_replication_slots = 10
max_wal_senders = 10

# Conexiones
listen_addresses = '*'
max_connections = 100
EOF
```

### 6. Configuración de pg_hba.conf
```bash
# Archivo: /etc/postgresql/17/main/pg_hba.conf
sudo tee /etc/postgresql/17/main/pg_hba.conf > /dev/null <<EOF
# TYPE  DATABASE        USER            ADDRESS                 METHOD
local   all             postgres                                peer
local   all             all                                     peer
host    all             all             127.0.0.1/32            scram-sha-256
host    all             all             ::1/128                 scram-sha-256
host    all             all             10.0.0.0/8              scram-sha-256
host    all             all             192.168.0.0/16          scram-sha-256
EOF
```

## 🔧 Optimizaciones de rendimiento

### Configuración RBD
Con `rbd map` el cliente es el del kernel (krbd): la caché y el QoS de `rbd config` son de librbd y aquí no se aplican. La profundidad de cola se fija al mapear (128 por defecto):

```bash
sudo rbd map pg_data/postgres_data --id postgres -o queue_depth=256
```

### Optimizaciones PostgreSQL
```sql
-- Configuración de base de datos
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
ALTER SYSTEM SET track_io_timing = on;
ALTER SYSTEM SET track_functions = all;

-- Crear usuario para monitoreo
CREATE USER ceph_monitor WITH PASSWORD 'secure_password';
GRANT pg_monitor TO ceph_monitor;
```

### Monitoreo de rendimiento
```bash
# IOPS del RBD
rbd perf image iostat pg_data   # recibe el pool y desglosa por imagen

# Latencia de Ceph
ceph osd perf

# Estadísticas PostgreSQL
psql -c "SELECT * FROM pg_stat_bgwriter;"
psql -c "SELECT * FROM pg_stat_database;"
```

## 🛡️ Alta disponibilidad

### Réplica de PostgreSQL
```bash
# En el nodo réplica, con su propio volumen y el usuario replicator creado en el primario
pg_basebackup -h master_ip -U replicator -D /var/lib/postgresql/data/pgdata -R -X stream
```

En `pg_hba.conf` del primario hace falta una línea `host replication` para esa réplica.

### Estrategia de backup
```bash
#!/bin/bash
# backup_postgres_ceph.sh
set -euo pipefail

DATE=$(date +%Y%m%d_%H%M%S)
SNAP_NAME="backup_$DATE"

# Snapshot atómico de datos + WAL; el CHECKPOINT acorta la recuperación
psql -c "CHECKPOINT;"
rbd snap create pg_data/postgres_data@$SNAP_NAME

# Exportar snapshot
rbd export pg_data/postgres_data@$SNAP_NAME /backup/postgres_$DATE.img

# Limpiar snapshots antiguos (mantener los 7 últimos)
rbd snap ls pg_data/postgres_data | grep backup | head -n -7 | awk '{print $2}' | xargs -r -I {} rbd snap rm pg_data/postgres_data@{}
```

Al restaurarlo, PostgreSQL arranca como tras un corte de luz y aplica el WAL. Prueba la restauración antes de fiarte.

## 📊 Monitoreo y troubleshooting

### Métricas clave
```bash
# Uso de storage
ceph df
rbd du pg_data/postgres_data

# Rendimiento PostgreSQL
psql -c "SELECT * FROM pg_stat_bgwriter;"
psql -c "SELECT * FROM pg_stat_database WHERE datname = 'postgres';"

# Logs de errores
tail -f /var/log/postgresql/postgresql-17-main.log
```

### Problemas comunes

#### Rendimiento lento
```bash
# Verificar latencia RBD
rbd perf image iostat pg_data --sort-by write-latency --iterations 10

# Ajustar parámetros PostgreSQL
# Aumentar shared_buffers si hay memoria disponible
# Ajustar work_mem basado en consultas complejas
```

#### Conectividad Ceph
```bash
# Verificar conectividad
ceph ping mon.a
ceph osd perf

# Ver logs de RBD
dmesg | grep rbd
journalctl -k | grep -i libceph
```

#### Recuperación de desastres
```bash
# Simular falla
sudo umount /var/lib/postgresql/data
sudo rbd unmap /dev/rbd/pg_data/postgres_data

# Recuperar
sudo rbd map pg_data/postgres_data
sudo mount /dev/rbd/pg_data/postgres_data /var/lib/postgresql/data
sudo systemctl start postgresql
```

## 🔄 Migración desde storage tradicional

### Estrategia de migración
```bash
# 1. Detener la aplicación para que no escriba
sudo systemctl stop myapp

# 2. Volcado completo en el servidor antiguo
pg_dumpall -h old_server -U postgres > full_backup.sql

# 3. Restaurar en el nuevo cluster sobre RBD
psql -U postgres -f full_backup.sql

# 4. Verificar y arrancar la aplicación contra el nuevo servidor
psql -U postgres -c "\l+"
sudo systemctl start myapp
```

## 📈 Escalado y crecimiento

### Añadir más OSDs
```bash
# Añadir nuevo OSD
ceph orch daemon add osd node-03:/dev/sdb

# Rebalancear datos
ceph balancer on
ceph balancer mode upmap
```

### Expandir pools
```bash
# Añadir más PGs si es necesario
ceph osd pool set pg_data pg_num 256
ceph osd pool set pg_data pgp_num 256

# Monitorear rebalanceo
ceph status
watch ceph -s
```

## Referencias

- [Ceph Documentation - RBD](https://docs.ceph.com/en/latest/rbd/)
- [Ceph Performance Tuning](https://docs.ceph.com/en/latest/rados/configuration/bluestore-config-ref/)
- [PostgreSQL Tuning](https://www.postgresql.org/docs/current/runtime-config.html)
- [Ceph](ceph/ceph_base.md)
- [PostgreSQL en Docker](../databases/postgres.md)
- [PostgreSQL en Alta Disponibilidad: replicación, Patroni y failover probado](../databases/postgresql_ha.md)
- [Ceph — Optimización y Planificación de Capacidad](ceph/ceph_tuning.md)