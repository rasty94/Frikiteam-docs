---
title: "Docker — Runtime Security (gVisor and Kata Containers)"
description: "Container runtime isolation with gVisor (runsc) and Kata Containers (microVMs): when to use each, installation, configuration with containerd/Docker, Kubernetes RuntimeClass, performance vs security, and limitations."
keywords: docker, security, gvisor, kata, sandboxing, runsc, containerd, runtimeclass, kubernetes, microvm, isolation, runtime
tags: ['docker', 'cybersecurity', 'containers']
updated: 2026-12-26
difficulty: advanced
estimated_time: 14 min
category: Containers
status: published
last_reviewed: 2026-12-26
prerequisites: ["Docker knowledge", "Container/Kubernetes fundamentals"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Docker — Runtime Security (gVisor and Kata Containers)

## 🎯 Introduction

Hardening an image is not enough if the container shares the host kernel directly. With the default runtime (`runc`), a container is just another host process isolated by namespaces, cgroups, and seccomp: any kernel isolation failure (a privilege-escalation CVE, a poorly filtered syscall) can turn into an escape to the host and its neighbors.

**Runtime isolation** (sandboxing) tackles that problem by placing a layer between the container and the real kernel. Here we cover the two mature solutions: **gVisor** (a userspace kernel) and **Kata Containers** (containers inside microVMs). We do not repeat image hardening, secrets, or scanning; for that see [Docker — Security and Scanning](docker_security.md), the natural companion to this guide.

!!! note "What this doc does NOT cover"
    `Dockerfile` hardening, non-root users, secret management, and vulnerability scanning. All of that lives in [docker_security.md](docker_security.md). Here we talk only about **kernel isolation at runtime**.

## 🧠 The shared-kernel problem

With `runc`, every container on the host shares a single Linux kernel. The attack surface is huge: hundreds of syscalls, drivers, filesystems, and networking subsystems. seccomp shrinks that surface, but it is still the same kernel for everyone.

```mermaid
graph TB
    subgraph runc["runc (default)"]
        C1[Container A] --> K1[Host kernel]
        C2[Container B] --> K1
        K1 --> HW1[Hardware]
    end

    subgraph gvisor["gVisor / runsc"]
        C3[Container A] --> S1["Sentry<br/>(userspace kernel)"]
        C4[Container B] --> S2["Sentry<br/>(userspace kernel)"]
        S1 --> K2[Host kernel<br/>very limited syscalls]
        S2 --> K2
        K2 --> HW2[Hardware]
    end

    subgraph kata["Kata Containers"]
        C5[Container A] --> VM1["microVM<br/>(own guest kernel)"]
        C6[Container B] --> VM2["microVM<br/>(own guest kernel)"]
        VM1 --> HYP[Hypervisor<br/>QEMU / Cloud Hypervisor]
        VM2 --> HYP
        HYP --> K3[Host kernel]
        K3 --> HW3[Hardware]
    end
```

- **gVisor** intercepts the container's syscalls and serves them from a kernel reimplemented in Go (the **Sentry**), which only makes a handful of real syscalls to the host.
- **Kata** boots each container (or pod) inside a lightweight **microVM** with its own guest kernel, isolated by hardware virtualization.

## 🔍 gVisor (runsc)

gVisor implements an application kernel in userspace. The **Sentry** process intercepts the container's syscalls (using the `systrap` platform by default, or KVM) and handles them without passing them to the real kernel. Filesystem access goes through a separate process, the **Gofer**, over its own protocol, LISAFS.

### Installation

```bash
# Download runsc and its containerd shim
(
  set -e
  ARCH=$(uname -m)
  URL=https://storage.googleapis.com/gvisor/releases/release/latest/${ARCH}
  wget ${URL}/gvisor.tar.zstd ${URL}/gvisor.tar.zstd.sha512
  sha512sum -c gvisor.tar.zstd.sha512
  sudo tar --zstd -xf gvisor.tar.zstd -C /usr/local/bin
  rm -f gvisor.tar.zstd gvisor.tar.zstd.sha512
)
```

### Configuration with Docker

```bash
# Register runsc as a Docker runtime
sudo runsc install
sudo systemctl reload docker
```

This adds the runtime to `/etc/docker/daemon.json`:

```json
{
  "runtimes": {
    "runsc": {
      "path": "/usr/local/bin/runsc"
    }
  }
}
```

Run a container with gVisor:

```bash
docker run --rm --runtime=runsc hello-world

# Check the kernel is the Sentry's, not the host's
docker run --rm --runtime=runsc alpine dmesg | head
# -> shows "Starting gVisor..." instead of the real kernel
```

### Configuration with containerd

In `/etc/containerd/config.toml`:

```toml
version = 3   # containerd 2.x

[plugins."io.containerd.cri.v1.runtime".containerd.runtimes.runsc]
  runtime_type = "io.containerd.runsc.v1"
```

```bash
sudo systemctl restart containerd
```

!!! tip "Debugging gVisor"
    Enable per-sandbox logs with `runsc --debug --debug-log=/tmp/runsc/`. It is the fastest way to spot an unsupported syscall that breaks an application.

## 🔍 Kata Containers (microVMs)

Kata boots each pod inside a lightweight VM using a hypervisor (QEMU by default, or Cloud Hypervisor / Firecracker). The container sees a full guest kernel, so isolation is guaranteed by hardware virtualization (VT-x/AMD-V), not just by software.

### Requirements

```bash
systemd-detect-virt                  # none = bare metal; kvm, vmware... = VM, nested virtualization needed
egrep -c '(vmx|svm)' /proc/cpuinfo   # > 0 = supported
ls -l /dev/kvm
```

!!! warning "Nested virtualization"
    On cloud VMs, Kata with QEMU needs **nested virtualization** enabled by the provider. Without `/dev/kvm`, the sandbox does not start. Firecracker and Cloud Hypervisor have the same KVM requirements.

### Installation

The old `kata-manager.sh` script has been retired. On Kubernetes the recommended path is the `kata-deploy` Helm chart; for Docker or a single node, the release tarball (see the [installation guide](https://kata-containers.github.io/kata-containers/installation/)):

```bash
VERSION=4.5.0   # check the latest one in the GitHub releases
ARCH=amd64      # arm64, s390x, ppc64le
curl -fsSL -o kata-static.tar.zst \
  "https://github.com/kata-containers/kata-containers/releases/download/${VERSION}/kata-static-${VERSION}-${ARCH}.tar.zst"
sudo tar --zstd -xf kata-static.tar.zst -C /   # everything lands under /opt/kata
```

Since Kata 4.0 the default runtime is `runtime-rs`, written in Rust. The shim is at `/opt/kata/runtime-rs/bin/containerd-shim-kata-v2` and the configuration files under `/opt/kata/share/defaults/kata-containers/runtime-rs/`.

### Configuration with Docker

With Docker 26 or later (tested by the project with QEMU), in `/etc/docker/daemon.json`:

```json
{
  "runtimes": {
    "kata": {
      "runtimeType": "/opt/kata/runtime-rs/bin/containerd-shim-kata-v2",
      "options": {
        "ConfigPath": "/opt/kata/share/defaults/kata-containers/runtime-rs/configuration-qemu-runtime-rs.toml"
      }
    }
  }
}
```

```bash
sudo systemctl restart docker
docker run --rm --runtime=kata alpine uname -r
# The kernel shown is the Kata guest kernel, different from the host one
```

### Configuration with containerd

```toml
version = 3   # containerd 2.x

[plugins."io.containerd.cri.v1.runtime".containerd.runtimes.kata]
  runtime_type = "io.containerd.kata.v2"
  runtime_path = "/opt/kata/runtime-rs/bin/containerd-shim-kata-v2"
  [plugins."io.containerd.cri.v1.runtime".containerd.runtimes.kata.options]
    ConfigPath = "/opt/kata/share/defaults/kata-containers/runtime-rs/configuration-qemu-runtime-rs.toml"
```

```bash
sudo systemctl restart containerd
```

!!! tip "Other hypervisors"
    Each hypervisor has its own configuration file: switch with `ConfigPath`, for example to Dragonball (`configuration-dragonball.toml`). Firecracker also needs a specific snapshotter.

## ☸️ Kubernetes integration (RuntimeClass)

Both runtimes are exposed to Kubernetes through the **RuntimeClass** resource. The `handler` must match the runtime name configured in containerd.

!!! note "With kata-deploy"
    The Helm chart creates the `RuntimeClass` objects for you, under other names (for example `kata-qemu-runtime-rs`). The one below is for the manual setup.

```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc          # matches [...runtimes.runsc]
---
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: kata
handler: kata           # matches [...runtimes.kata]
```

Assign a pod to a sandboxed runtime:

```yaml
apiVersion: v1
kind: Pod
metadata:
  name: untrusted-workload
spec:
  runtimeClassName: gvisor      # or "kata"
  containers:
    - name: app
      image: nginx:1.27-alpine
```

!!! note "Dedicated nodes"
    It is common to label/taint nodes that have the runtime installed and let the `RuntimeClass` select them via `scheduling.nodeSelector`/`tolerations`, so you don't require gVisor or Kata on every node in the cluster.

```yaml
# RuntimeClass fragment scheduling onto labeled nodes
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: kata
handler: kata
scheduling:
  nodeSelector:
    katacontainers.io/kata-runtime: "true"
  tolerations:
    - key: "kata"
      operator: "Exists"
      effect: "NoSchedule"
```

## ⚖️ Comparison: runc vs gVisor vs Kata

| Criterion                   | runc (default)              | gVisor (runsc)                  | Kata Containers                    |
|-----------------------------|-----------------------------|---------------------------------|------------------------------------|
| Isolation mechanism         | Namespaces + cgroups + seccomp | Userspace kernel (Sentry)    | microVM with its own guest kernel  |
| Syscall surface to host     | Wide (mitigable with seccomp)| Very small                     | Only the hypervisor's              |
| Kernel                      | Shared with the host        | Reimplemented (Go)              | Independent Linux guest kernel     |
| Boot overhead               | Minimal                     | Low                             | Medium (VM boot)                   |
| I/O / syscall overhead      | Native                      | Noticeable on I/O-heavy loads   | Low-medium (virtio)                |
| Syscall compatibility       | Full                        | Partial (implemented subset)    | Full (real kernel)                 |
| Requires HW virtualization  | No                          | No                              | Yes (VT-x/AMD-V or nested)         |
| GPU / device access         | Direct                      | Limited                         | Via passthrough (more complex)     |
| Ideal use case              | Trusted workloads           | Multi-tenant, untrusted code    | Strong VM-grade isolation          |

## 🧭 When to use each

!!! tip "Rule of thumb"
    - **runc**: your own trusted workloads where performance is king.
    - **gVisor**: running untrusted or multi-tenant code (serverless functions, CI sandboxes, user code execution) with fast boot, accepting some I/O overhead and partial syscall compatibility.
    - **Kata**: you need VM-grade isolation, full syscall compatibility, or strict compliance, and you can pay the hypervisor cost and require hardware virtualization.

## ⚠️ Limitations

!!! warning "gVisor"
    - Does not implement 100% of syscalls: apps using exotic kernel interfaces may fail or degrade.
    - Noticeable overhead on network- or disk-heavy I/O due to the Sentry/Gofer indirection.
    - Limited support for GPUs and special devices.

!!! warning "Kata Containers"
    - Requires hardware virtualization; in the cloud, `nested virtualization` enabled.
    - Higher memory usage per microVM and slower boot than runc/gVisor.
    - Device passthrough (GPU, SR-IOV networking) is more complex to configure.

## References

- [Docker — Security and Scanning](docker_security.md) — image hardening, secrets, and scanning (companion to this guide).
- [Docker — Base](docker_base.md)
- [Docker — Optimizations](docker_optimizations.md)
- [gVisor — Official documentation](https://gvisor.dev/docs/)
- [Kata Containers — Official documentation](https://github.com/kata-containers/kata-containers/tree/main/docs)
- [Kubernetes — RuntimeClass](https://kubernetes.io/docs/concepts/containers/runtime-class/)
