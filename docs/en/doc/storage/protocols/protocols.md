---
title: "Storage Protocols and Metrics"
tags: ['storage', 'performance', 'benchmarks']
description: Overview of storage protocols (iSCSI, NFS, SMB, Ceph RBD, S3), key metrics (IOPS, latency, throughput), and measurement best practices.
keywords: iops, latency, throughput, iSCSI, NFS, SMB, rbd, s3, storage protocols, metrics
updated: 2026-12-27
difficulty: advanced
estimated_time: 14 min
category: Storage
status: published
last_reviewed: 2026-12-26
prerequisites: ["Basic DevOps knowledge"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Storage Protocols and Metrics

Picking storage by looking only at raw terabytes goes sideways as soon as a database hits write latency or a backup saturates the link. Before choosing between iSCSI, NFS, SMB, RBD or S3, it helps to know which protocol fits each workload and which metrics — IOPS, latency and throughput — actually matter when sizing and operating storage.

## Common protocols

- **iSCSI**: Block over IP, typically used in VM environments and databases.
- **NFS**: Network file system, used by applications that need to share files.
- **SMB/CIFS**: File protocols oriented toward Windows environments and shared files.
- **RBD (Ceph RADOS Block Device)**: Ceph's native distributed block device.
- **S3 / Object Storage**: Object interface, suitable for backups, unstructured data and lakes.

## Key metrics

- **IOPS** (operations per second): measures the number of I/O operations.
- **Latency** (ms): average response time per operation (p99, p95).
- **Throughput** (MB/s): effective bandwidth for sequential operations.
- **Queue depth**: queue depth on hosts and controllers.
- **Utilization**: CPU/network/disk usage on storage nodes.

## Measurement best practices

- Establish peaks and patterns: measure both sustained loads and peaks.
- Use tools: `fio` for block, `rclone`/`s3bench` for object, `iperf` for network.
- Measure latency percentiles (p50/p95/p99), not just averages.
- Correlate with network and CPU metrics to identify bottlenecks.

## Operational recommendations

- Reserve headroom for peaks (e.g., +30% IOPS/throughput).
- Avoid overprovisioning in critical tiers.
- Use QoS/limits when needed to isolate workloads.

## Deep dive into NFS: versions and pNFS

- **NFSv3**: very widespread, essentially stateless design (locks are handled via lockd), simple but limited in features such as delegations and sessions.

- **NFSv4 (4.0 / 4.1 / 4.2)**: NFSv4 unifies authentication, locking and state into the protocol itself. Later versions add:

  - **NFSv4.1**: introduces sessions and, among other extensions, implements pNFS (Parallel NFS), which allows data to be accessed in parallel directly on the data servers using different layouts (file, block, object).

  - **NFSv4.2**: adds advanced operations such as server-side copy, sparse files, and improvements in attributes and performance.

> pNFS (Parallel NFS): allows I/O to scale by spreading data across multiple data servers. It requires support on the client, metadata server and data servers; there are **FILE**, **BLOCK** and **OBJECT** layout types. It's useful for workloads with high parallelism (HPC, large data clusters).

## `fio` — practical examples

Run `fio` against an NFS mount point or a block device to measure behavior. Common examples:

!!! danger "Write tests destroy data"
    Without `--filename`, these examples create files in the current directory. If you point `--filename` at a block device, the write tests erase whatever is on it.

1) Random mixed read/write (4k):

```bash
fio --name=randrw --ioengine=libaio --direct=1 --rw=randrw --bs=4k --size=1G \
  --numjobs=4 --runtime=60 --time_based --iodepth=32 --group_reporting \
  --output-format=json --output=randrw.json
```

1) Sequential read (1M) — measuring throughput:

```bash
fio --name=seqread --ioengine=libaio --direct=1 --rw=read --bs=1M --size=10G \
  --numjobs=1 --runtime=60 --time_based --group_reporting --output-format=json
```

1) Random write stress (4k):

```bash
fio --name=randwrite --ioengine=libaio --direct=1 --rw=randwrite --bs=4k --size=2G \
  --numjobs=8 --runtime=120 --time_based --iodepth=64 --group_reporting --output-format=json
```

1) Example job file (`fio_job.ini`):

```ini
[global]
ioengine=libaio
direct=1
time_based
runtime=60
group_reporting
size=1G

[randread]
bs=4k
rw=randread
iodepth=32
numjobs=4

[randwrite]
bs=4k
rw=randwrite
iodepth=32
numjobs=4
```

Basic interpretation of results:

- **IOPS** and **BW** (bandwidth) report on capacity.
- **lat (latency)** in percentiles (p50/p95/p99) shows stability and spikes.
- Correlate iodepth/numjobs to understand whether the system is CPU/IO/network bound.

Recommendations for NFS testing

- Adjust `rsize`/`wsize` at mount time if needed. `noatime` and `nodiratime` [have no effect on NFS mounts](https://man7.org/linux/man-pages/man5/nfs.5.html).
- Run tests from several clients to simulate real concurrency.
- Make sure the network (MTU, switch buffers) doesn't become a bottleneck.

## Diagnostics by protocol

`fio` tells you how a volume performs; to find out why it misbehaves, look at each layer from the client while the load is running. Check the network first: with MTU 9000, `ping -M do -s 8972 <array_ip>` ([`ping`](https://man7.org/linux/man-pages/man8/ping.8.html)) must answer; if it fails and a normal ping does not, some hop does not accept jumbo frames. Growing error and drop counters in [`ethtool -S <interface>`](https://man7.org/linux/man-pages/man8/ethtool.8.html) point to the link, and [`ss -tin`](https://man7.org/linux/man-pages/man8/ss.8.html) shows TCP retransmissions per connection.

For block (iSCSI, NVMe-oF, RBD), use [`iostat -x 5`](https://man7.org/linux/man-pages/man1/iostat.1.html): `r_await` and `w_await` are latency in ms including queue time, and `aqu-sz` the average queue. Latency and queue rising together while IOPS do not means saturation. Do not trust `%util` on arrays or SSDs, which serve requests in parallel.

### iSCSI

```bash
iscsiadm -m session -P 3    # state of each session, portal, parameters and attached disks
multipath -ll               # paths per LUN and their state
dmesg -T | grep -iE 'iscsi|connection|multipath'
```

- Fewer sessions than expected: the login to some portal is missing ([open-iscsi README](https://github.com/open-iscsi/open-iscsi/blob/master/README)).
- `faulty` paths: unusable; check cable, switch or controller. `ghost` is a standby path, normal on active/passive arrays ([`multipathd`](https://github.com/opensvc/multipath-tools/blob/master/multipathd/multipathd.8.in)).
- I/O frozen and then errors: the NOP-Out timed out and `replacement_timeout` is running. With multipath, a high value delays failover.

### NFS

```bash
nfsstat -m               # version, rsize/wsize, proto and options actually negotiated
nfsiostat 5 /mnt/datos   # ops/s, retrans, RTT and total time per read and write
nfsstat -c -r            # client RPC calls and retransmissions
```

In [`nfsiostat`](https://man7.org/linux/man-pages/man8/nfsiostat.8.html), `avg RTT` is network plus server time and `avg exe` adds the wait on the client:

- High RTT: look at the network and the server.
- `exe` well above RTT: requests are queuing on the client before they leave.
- Growing `retrans`: network loss or a server that does not answer in time.
- `rsize`/`wsize` smaller than you asked for: the negotiated value wins ([`nfsstat -m`](https://man7.org/linux/man-pages/man8/nfsstat.8.html)).

### NVMe-oF (TCP)

```bash
modprobe nvme-tcp
nvme discover --transport=tcp --traddr=<ip> --trsvcid=8009   # subsystems announced by the target
nvme connect --transport=tcp --traddr=<ip> --trsvcid=4420 --nqn=<nqn>
nvme list-subsys             # controllers (paths) of each subsystem and their state
nvme smart-log /dev/nvme0    # warnings and media errors reported by the device
```

Ports 8009 (discovery) and 4420 (I/O) are the usual ones; use whatever your array publishes. Syntax: [`discover`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-discover.txt), [`connect`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-connect.txt), [`list-subsys`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-list-subsys.txt) and [`smart-log`](https://github.com/linux-nvme/nvme-cli/blob/master/Documentation/nvme-smart-log.txt) (in the development branch, an alias of `nvme log smart`).

- A path in `connecting` rather than `live`: the host is retrying; check network and target ([states in the kernel](https://github.com/torvalds/linux/blob/master/drivers/nvme/host/sysfs.c)).
- Fewer paths than expected: a `connect` is needed for each target IP.

### RBD, SMB and S3

```bash
rbd perf image iostat <pool>   # IOPS, bandwidth and latency per image
ceph osd perf                  # commit and apply latency per OSD
cifsiostat 5                   # operations and bytes per mounted SMB share
cat /proc/fs/cifs/Stats        # requests and failures by operation type
curl -s -o /dev/null -w 'tcp %{time_connect} tls %{time_appconnect} ttfb %{time_starttransfer} total %{time_total}\n' '<presigned_url>'
```

- RBD: one image hogging IOPS is a noisy neighbour ([`rbd`](https://docs.ceph.com/en/latest/man/8/rbd/)); an OSD with much higher latency than the rest points to its disk or node ([`ceph`](https://docs.ceph.com/en/latest/man/8/ceph/)).
- SMB: growing failures in [`Stats`](https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/cifs/usage.rst) mean checking the server log; for the fields, [`cifsiostat`](https://github.com/sysstat/sysstat/blob/master/man/cifsiostat.in).
- S3: [`curl`](https://curl.se/docs/manpage.html) timings are cumulative. A long gap between TLS and first byte is the service; between first byte and total, the transfer. A `503 Slow Down` asks you to reduce or spread requests ([AWS](https://docs.aws.amazon.com/AmazonS3/latest/userguide/optimizing-performance.html)).

## Quick choice: iSCSI vs NFS vs SMB
- **Databases/VMs**: iSCSI/RBD (block) for latency and queue control; multipath and ALUA enabled.
- **Shared between apps**: NFSv4.1 (pNFS if applicable) for file workloads or RWX in containers.
- **Users/Office**: SMB for desktop and profiles; enable signing/encryption per policy.
- **RWX containers**: NFS (CSI) or SMB CSI if the app requires Windows ACLs.
- **RWO containers**: RBD/iSCSI CSI for databases on Kubernetes.

## Restic/Borg with distributed storage (Ceph/MinIO)
- **Repository**: S3 (Ceph RGW/MinIO) with versioning enabled; use dedicated buckets per environment.
- **Concurrency**: limit `--limit-upload`/`--max-repack-size` to avoid saturating OSDs during recompaction.
- **Encryption**: keys managed outside the cluster; periodic rotation and restore testing.
- **Retention**: `keep-daily/weekly/monthly` policies; schedule `restic forget --prune` off peak hours.
- **Health**: monthly restore tests into an isolated bucket; validate backend latency/throughput.

## Storage optimization for containers (Kubernetes + CSI)
- **StorageClasses**: define per tier (`gold/silver/bronze`) with the appropriate `reclaimPolicy` (`Retain` prod, `Delete` dev).
- **Binding**: `volumeBindingMode: WaitForFirstConsumer` to avoid scheduling on nodes without storage connectivity.
- **RWX**: NFS/SMB CSI or RWX-type provisioner solutions; validate `fsGroup` and permissions.
- **Snapshots/clones**: create a `VolumeSnapshotClass` and use clones for quick testing.
- **Topology**: use `allowedTopologies` and zone/rack labels to avoid unnecessary cross-rack mounts.

Example StorageClass (block):

```yaml
apiVersion: storage.k8s.io/v1
kind: StorageClass
metadata:
  name: gold-rbd
# Fragment: clusterID and the Rook Secret references are missing
provisioner: rook-ceph.rbd.csi.ceph.com
parameters:
  pool: rbd-gold
  imageFeatures: layering,exclusive-lock,object-map,fast-diff,deep-flatten
allowVolumeExpansion: true
reclaimPolicy: Delete
volumeBindingMode: WaitForFirstConsumer
```

## Related links

- [fio Example](examples/fio_example.md) — how to measure IOPS, latency and bandwidth without fooling yourself, with the four canonical profiles and the mistakes that invalidate a measurement.
- [Kubernetes CSI](../kubernetes_csi.md) — these same protocols seen from dynamic volume provisioning.

---

## References

- [RFC 7530: NFSv4.0](https://www.rfc-editor.org/rfc/rfc7530)
- [RFC 8881: NFSv4.1](https://www.rfc-editor.org/rfc/rfc8881)
- [RFC 7143: iSCSI](https://www.rfc-editor.org/rfc/rfc7143)
- [fio: documentation](https://fio.readthedocs.io/en/latest/fio_doc.html)
