---
title: "Ceph - Scalable Distributed Storage System"
tags: ['storage', 'ceph']
description: "Discover Ceph: highly scalable and reliable distributed storage system. Learn about its architecture, installation and use cases in cloud and data center environments."
keywords: "Ceph, distributed storage, storage, OSD, MON, MGR, MDS, cloud storage, big data"
sync_date: "2025-11-15"
updated: 2026-12-26
last_reviewed: 2026-12-26
difficulty: beginner
category: Storage
status: published
estimated_time: 3 min
prerequisites: ["None"]
---

Ceph is a distributed storage system that provides highly scalable and reliable storage for large amounts of data. It is designed to be self-managing, self-healing, and self-optimizing, making it ideal for cloud storage environments and data centers.

![Ceph Logo](ceph_logo.png){width=50%}
## Main Features

- **Scalability**: Ceph can scale from a few nodes to thousands of nodes, allowing for seamless growth.
- **Reliability**: It uses replication and erasure coding to ensure data integrity.
- **Self-management**: Ceph self-repairs and self-optimizes, reducing the need for manual intervention.
- **Flexibility**: Supports multiple storage interfaces, including block, object, and file systems.

## Ceph Architecture

Ceph consists of several key components:

- **Ceph Monitors (MON)**: Maintain a map of the cluster and ensure data consistency.
- **Ceph OSD Daemons (OSD)**: Store data and handle replication and recovery operations.
- **Ceph Manager Daemons (MGR)**: Provide additional functionalities such as monitoring and cluster management.
- **Ceph Metadata Servers (MDS)**: Manage metadata for the CephFS file system.

![Ceph Architecture](Estructura_Ceph.png){width=80%}

## Use Cases

- **Cloud Storage**: Ceph is ideal for cloud service providers needing scalable and reliable storage.
- **Big Data**: Ceph can handle large volumes of data, making it suitable for Big Data applications.
- **Backup and Recovery**: Ceph's replication and erasure coding ensure that data is always available and protected.

## Basic Installation with cephadm (Umbrella release)

As of 26 December 2026 the supported series are Umbrella (21.2) and Tentacle (20.2); Reef went end of life in March 2026 ([releases](https://docs.ceph.com/en/latest/releases/)). The steps follow the [cephadm install guide](https://docs.ceph.com/en/latest/cephadm/install/):

1. **Prepare the nodes**: at least three, with Python 3.9 or later, Podman or Docker, LVM2, time synchronization and empty disks.
2. **Download cephadm** on the initial node.
    ```bash
    curl --fail --silent --show-error --remote-name --location https://download.ceph.com/rpm-21.2.2/el9/noarch/cephadm
    chmod +x cephadm
    ```
3. **Deploy the cluster**.
    ```bash
    sudo ./cephadm bootstrap --mon-ip <INITIAL_NODE_IP>
    ```
4. **Add nodes**: first the cluster's SSH key, then the host. `ceph` commands run inside `sudo ./cephadm shell`.
    ```bash
    ssh-copy-id -f -i /etc/ceph/ceph.pub root@<NODE_NAME>
    ceph orch host add <NODE_NAME> <NODE_IP>
    ```
5. **Create the OSDs**: check first which disks it will use. The service stays active and will also take any empty disk you add later.
    ```bash
    ceph orch apply osd --all-available-devices --dry-run
    ceph orch apply osd --all-available-devices
    ```
6. **Verify the installation**.
    ```bash
    ceph -s
    ```

For more details, you can refer to the [official Ceph documentation](https://docs.ceph.com/en/latest/).

## References

- [ceph.io](https://ceph.io/en/)
- [docs.ceph.com](https://docs.ceph.com/)
- [github.com/ceph/ceph](https://github.com/ceph/ceph)
- [wiki.ceph.com](https://docs.ceph.com/en/latest/)
- [r/ceph](https://www.reddit.com/r/ceph/)
- [official Ceph documentation](https://docs.ceph.com/en/latest/)
