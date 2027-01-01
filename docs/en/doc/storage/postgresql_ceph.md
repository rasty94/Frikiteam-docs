---
title: "Storage for Databases: PostgreSQL + Ceph"
description: "Configuring PostgreSQL on Ceph RBD: architecture, I/O tuning, replication and latency bottlenecks for critical databases."
tags: ['storage', 'ceph', 'databases', 'performance']
category: Storage
updated: 2027-01-01
last_reviewed: 2026-12-26
difficulty: advanced
status: published
estimated_time: 21 min
prerequisites: ["Basic DevOps knowledge"]
---

# Storage for Databases: PostgreSQL + Ceph

Running PostgreSQL on distributed storage like Ceph RBD gives you automatic replication and flexibility, but leave the defaults untouched and write latency (`fsync` and WAL) will choke the database. Here we walk through the architecture, tuning both Ceph and PostgreSQL, and avoiding the usual bottlenecks.

## 🏗️ Architecture

### Main Components

```mermaid
graph TD
    A[PostgreSQL] --> B[RBD Block Device]
    B --> C[Ceph Cluster]
    C --> D[OSD Nodes]
    C --> E[Monitor Nodes]
    C --> F[Manager Nodes]

    G[Client] --> A
```

**Benefits of this combination:**
- ✅ **Scalability**: Virtually unlimited storage
- ✅ **HA**: Automatic data replication
- ✅ **Performance**: RBD optimized for databases
- ✅ **Backup**: Consistent snapshots
- ✅ **Recovery**: Minimal RTO/RPO

## 📋 Prerequisites

### Ceph Cluster
```bash
# Check cluster status
ceph status
ceph health

# Check available pools
ceph osd pool ls
```

### PostgreSQL Node
```bash
# Install Ceph tools
sudo apt update
sudo apt install ceph-common

# On the Ceph admin node: an RBD-only user, not the admin key
ceph auth get-or-create client.postgres mon 'profile rbd' \
  osd 'profile rbd pool=pg_data, profile rbd pool=pg_backup' \
  mgr 'profile rbd' \
  -o ceph.client.postgres.keyring

# Copy configuration and key to the PostgreSQL node
sudo scp ceph-admin:/etc/ceph/ceph.conf /etc/ceph/
sudo scp ceph-admin:ceph.client.postgres.keyring /etc/ceph/

# On this node, rbd commands use that user
export CEPH_ARGS="--id postgres"
```

## 🚀 Step-by-step Configuration

### 1. Create RBD-optimized pool
```bash
# Pool for PostgreSQL data (WAL included)
ceph osd pool create pg_data 128 128
ceph osd pool set pg_data size 3
ceph osd pool set pg_data min_size 2
rbd pool init pg_data

# Pool for backups
ceph osd pool create pg_backup 128 128
rbd pool init pg_backup
```

!!! warning "Data and WAL in the same image"
    An RBD snapshot is atomic within one image. If you move `pg_wal` to another one, two separate snapshots do not make a recoverable copy. [PostgreSQL documentation](https://www.postgresql.org/docs/current/backup-file.html).

### 2. Create the RBD image
```bash
# Image for data and WAL (100GB)
rbd create pg_data/postgres_data --size 100G

# Verify creation
rbd ls pg_data
rbd info pg_data/postgres_data
```

### 3. Map and format RBD
```bash
# Map the device
sudo rbd map pg_data/postgres_data --id postgres

# Verify mapping
rbd showmapped

# Format with XFS (recommended for PostgreSQL)
sudo mkfs.xfs /dev/rbd/pg_data/postgres_data

# Mount
sudo mkdir -p /var/lib/postgresql/data
sudo mount /dev/rbd/pg_data/postgres_data /var/lib/postgresql/data
```

### 4. Install and configure PostgreSQL
```bash
# Install PostgreSQL
sudo apt install postgresql postgresql-contrib

# Stop service
sudo systemctl stop postgresql

# Initialize the cluster inside the volume (change 17 to your version)
sudo chown postgres:postgres /var/lib/postgresql/data
sudo -u postgres /usr/lib/postgresql/17/bin/initdb -D /var/lib/postgresql/data/pgdata
```

### 5. PostgreSQL Configuration for Ceph
```bash
# File: /etc/postgresql/17/main/postgresql.conf
sudo tee /etc/postgresql/17/main/postgresql.conf > /dev/null <<EOF
# Configuration optimized for Ceph RBD
data_directory = '/var/lib/postgresql/data/pgdata'
hba_file = '/etc/postgresql/17/main/pg_hba.conf'
ident_file = '/etc/postgresql/17/main/pg_ident.conf'

# Memory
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

# Replication (if applicable)
max_replication_slots = 10
max_wal_senders = 10

# Connections
listen_addresses = '*'
max_connections = 100
EOF
```

### 6. pg_hba.conf Configuration
```bash
# File: /etc/postgresql/17/main/pg_hba.conf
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

## 🔧 Performance Optimizations

### RBD Configuration
With `rbd map` the client is the kernel one (krbd): the cache and QoS settings of `rbd config` belong to librbd and do not apply here. Queue depth is set when mapping (128 by default):

```bash
sudo rbd map pg_data/postgres_data --id postgres -o queue_depth=256
```

### PostgreSQL Optimizations
```sql
-- Database configuration
ALTER SYSTEM SET shared_preload_libraries = 'pg_stat_statements';
ALTER SYSTEM SET track_io_timing = on;
ALTER SYSTEM SET track_functions = all;

-- Create user for monitoring
CREATE USER ceph_monitor WITH PASSWORD 'secure_password';
GRANT pg_monitor TO ceph_monitor;
```

### Performance Monitoring
```bash
# RBD IOPS
rbd perf image iostat pg_data   # takes the pool and breaks it down by image

# Ceph latency
ceph osd perf

# PostgreSQL statistics
psql -c "SELECT * FROM pg_stat_bgwriter;"
psql -c "SELECT * FROM pg_stat_database;"
```

## 🛡️ High Availability

### PostgreSQL replica
```bash
# On the replica node, with its own volume and the replicator user created on the primary
pg_basebackup -h master_ip -U replicator -D /var/lib/postgresql/data/pgdata -R -X stream
```

The primary's `pg_hba.conf` needs a `host replication` line for that replica.

### Backup Strategy
```bash
#!/bin/bash
# backup_postgres_ceph.sh
set -euo pipefail

DATE=$(date +%Y%m%d_%H%M%S)
SNAP_NAME="backup_$DATE"

# Atomic snapshot of data + WAL; CHECKPOINT shortens recovery
psql -c "CHECKPOINT;"
rbd snap create pg_data/postgres_data@$SNAP_NAME

# Export snapshot
rbd export pg_data/postgres_data@$SNAP_NAME /backup/postgres_$DATE.img

# Clean old snapshots (keep the last 7)
rbd snap ls pg_data/postgres_data | grep backup | head -n -7 | awk '{print $2}' | xargs -r -I {} rbd snap rm pg_data/postgres_data@{}
```

When restored, PostgreSQL starts as after a power cut and replays the WAL. Test the restore before trusting it.

## 📊 Monitoring and Troubleshooting

### Key Metrics
```bash
# Storage usage
ceph df
rbd du pg_data/postgres_data

# PostgreSQL performance
psql -c "SELECT * FROM pg_stat_bgwriter;"
psql -c "SELECT * FROM pg_stat_database WHERE datname = 'postgres';"

# Error logs
tail -f /var/log/postgresql/postgresql-17-main.log
```

### Common Issues

#### Slow Performance
```bash
# Check RBD latency
rbd perf image iostat pg_data --sort-by write-latency --iterations 10

# Adjust PostgreSQL parameters
# Increase shared_buffers if memory available
# Adjust work_mem based on complex queries
```

#### Ceph Connectivity
```bash
# Check connectivity
ceph ping mon.a
ceph osd perf

# Check RBD logs
dmesg | grep rbd
journalctl -k | grep -i libceph
```

#### Disaster Recovery
```bash
# Simulate failure
sudo umount /var/lib/postgresql/data
sudo rbd unmap /dev/rbd/pg_data/postgres_data

# Recover
sudo rbd map pg_data/postgres_data
sudo mount /dev/rbd/pg_data/postgres_data /var/lib/postgresql/data
sudo systemctl start postgresql
```

## 🔄 Migration from Traditional Storage

### Migration Strategy
```bash
# 1. Stop the application so it stops writing
sudo systemctl stop myapp

# 2. Full dump on the old server
pg_dumpall -h old_server -U postgres > full_backup.sql

# 3. Restore into the new cluster on RBD
psql -U postgres -f full_backup.sql

# 4. Verify and start the application against the new server
psql -U postgres -c "\l+"
sudo systemctl start myapp
```

## 📈 Scaling and Growth

### Adding More OSDs
```bash
# Add new OSD
ceph orch daemon add osd node-03:/dev/sdb

# Rebalance data
ceph balancer on
ceph balancer mode upmap
```

### Expanding Pools
```bash
# Add more PGs if necessary
ceph osd pool set pg_data pg_num 256
ceph osd pool set pg_data pgp_num 256

# Monitor rebalancing
ceph status
watch ceph -s
```

## References

- [Ceph Documentation - RBD](https://docs.ceph.com/en/latest/rbd/)
- [Ceph Performance Tuning](https://docs.ceph.com/en/latest/rados/configuration/bluestore-config-ref/)
- [PostgreSQL Tuning](https://www.postgresql.org/docs/current/runtime-config.html)
- [Ceph - Scalable Distributed Storage System](ceph/ceph_base.md)
- [PostgreSQL on Docker](../databases/postgres.md)
- [PostgreSQL High Availability: replication, Patroni and tested failover](../databases/postgresql_ha.md)
- [Ceph — Optimization and Capacity Planning](ceph/ceph_tuning.md)