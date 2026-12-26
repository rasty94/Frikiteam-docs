---
title: "Untrusted code in a container: put gVisor or Kata in between"
description: "A normal container shares the kernel with the host. How to put gVisor in the middle with Docker, how to check it and when moving to Kata pays off."
updated: 2026-12-26
---

You are about to run something you didn't write: a script a user uploads, the tests of a pull request from a stranger, a tool downloaded from a repository with three stars. The first idea is to put it in a container.

That helps, but less than it seems. With the usual runtime, `runc`, a container is a host process with a trimmed view of the world. The kernel serving its calls is the same one serving everything else, and a privilege escalation bug in that kernel works just as well from inside. Removing permissions [shrinks the surface a lot](docker_security.md), and you should do it anyway, but the kernel is still shared.

The alternative is to put something in between.

## gVisor, the first step

[gVisor](https://gvisor.dev/docs/) is a reimplemented kernel that runs as one more program, in user space. The container talks to it, and it is gVisor that makes a very small set of calls to the real kernel. It needs no hardware virtualization, so it also works on an ordinary rented VM.

The [manual installation](https://gvisor.dev/docs/user_guide/install/) downloads a package, verifies its checksum and unpacks it. You need `zstd`:

```bash
(
  set -e
  ARCH=$(uname -m)
  URL=https://storage.googleapis.com/gvisor/releases/release/latest/${ARCH}
  wget ${URL}/gvisor.tar.zstd ${URL}/gvisor.tar.zstd.sha512
  sha512sum -c gvisor.tar.zstd.sha512
  sudo tar --zstd -xf gvisor.tar.zstd -C /usr/local/bin
  rm -f gvisor.tar.zstd gvisor.tar.zstd.sha512
)
sudo /usr/local/bin/runsc install
sudo systemctl reload docker
```

If you used instructions that downloaded `runsc` on its own, those downloads no longer exist. There is also an apt repository, which is what I would pick on a server so it gets updated along with everything else.

`runsc install` adds a runtime to Docker's configuration without changing the default. You decide container by container:

```bash
docker run --rm --runtime=runsc hello-world
docker run --rm --runtime=runsc alpine dmesg | head
```

The second command is the check. Where you would expect your machine's boot messages you should see `Starting gVisor...`. It is good for verifying your setup; don't rely on it as a guarantee from inside an application.

## What you pay

gVisor does not implement every system call. Most ordinary applications don't notice; those doing unusual things with the kernel may fail, and those doing heavy disk or network I/O run slower. GPU and device access is limited.

When something fails only under `runsc`, register a second runtime with traces and repeat:

```bash
sudo runsc install --runtime runsc-debug -- --debug --debug-log=/tmp/runsc-debug/
sudo systemctl reload docker
docker run --rm --runtime=runsc-debug mi-imagen
```

Try your real workload before deciding. No overhead figure is any use to you until you measure it with your own.

## When you want a virtual machine

[Kata Containers](https://kata-containers.github.io/kata-containers/installation/) takes another route: it boots each container inside a lightweight virtual machine with its own kernel. The application sees a complete Linux, so the compatibility problems go away, and the hypervisor draws the boundary.

In return it uses more memory, takes longer to start and requires `/dev/kvm`. On a cloud VM that means the provider has to allow nested virtualization. Check before installing anything:

```bash
ls -l /dev/kvm
```

For Docker or a single node you install it from the package of each release; on Kubernetes, with the `kata-deploy` Helm chart. The `kata-manager.sh` script you will see in old guides has been retired.

This is how I would choose: your own trusted code, `runc`. Third-party code on a machine without virtualization, or many sandboxes that start and die quickly, gVisor. If something doesn't work under gVisor or you are required to have virtual machine isolation, Kata.

## On Kubernetes

Both are exposed through a [`RuntimeClass`](https://kubernetes.io/docs/concepts/containers/runtime-class/) object. With the runtime already installed and declared in containerd on the nodes:

```yaml
apiVersion: node.k8s.io/v1
kind: RuntimeClass
metadata:
  name: gvisor
handler: runsc
---
apiVersion: v1
kind: Pod
metadata:
  name: codigo-ajeno
spec:
  runtimeClassName: gvisor
  containers:
    - name: app
      image: nginx:1.30-alpine
```

The `handler` has to match the runtime name in containerd. If only some nodes have it, add `scheduling.nodeSelector` to the `RuntimeClass` so pods land where they can start.

Everything else is still needed: resource limits, a restricted network and no secrets within reach. A sandbox that can call your internal network is a problem even if it never escapes.

None of this was run on a machine for this article; the commands come from each project's documentation.

## Where to go next

The containerd and Kata configuration, with the comparison table, is in the [runtime security page of the documentation](https://docs.frikiteam.es/en/doc/docker/docker_runtime_security/).
