---
title: "The server is slow: what to look at first from the terminal"
description: "An order for diagnosing a slow machine over SSH: CPU, disk and memory pressure, then the tool that points at the culprit."
updated: 2026-12-26
---

A service is slow, you're in over SSH and the dashboard says CPU is at 70%. Yesterday, when everything was fine, it said much the same. The graph tells you how the machine has been doing. What you need now is to know what is happening to it at this moment and who is causing it.

The temptation is to open `top` and stare until something stands out. It pays more to ask first which resource is missing.

## Load is not a percentage

```bash
uptime
nproc
```

The load average counts processes that want to run and also those in uninterruptible sleep, usually waiting on disk or network. An 8 on an 8-core machine can be a CPU with just enough to do, or an NFS that doesn't answer with the CPU idle and eight processes waiting for it. Same number, two different faults. Always divide it by the cores and draw no further conclusions from it.

## Ask about pressure

Since version 4.20 Linux has a figure that does tell the cases apart, [PSI](https://docs.kernel.org/accounting/psi.html):

```bash
grep . /proc/pressure/*
```

The `some` line shows what share of recent time at least one task was stalled waiting for that resource; `full`, what share all those with work to do were. Look at `avg10`, the last ten seconds, and compare it with `avg300` to see whether it's getting worse.

If CPU goes up, you're short of CPU. If `io` goes up, even with a quiet CPU, look at the disk or network storage. If `memory` has a non-zero `full`, there are moments when nothing progresses for lack of memory. And if nothing goes up, stop looking inside: check DNS, the network or the remote service you depend on.

## Find the culprit

For CPU or memory, `btop`. It shows processes with graphs, `f` filters by name and `e` arranges them as a tree so you can see who launched whom. The `t` and `k` keys terminate or kill the selected process, so check where you are before pressing them.

```bash
sudo apt install btop iotop
btop
```

For disk, first who is writing and then how long the device takes:

```bash
sudo iotop -oPa
iostat -xz 2
```

`iostat` comes in the `sysstat` package. Watch `r_await` and `w_await`, the milliseconds each read or write waits. `%util` is misleading on SSDs and NVMe, which serve many requests at once.

If it looks like a network problem, `sudo ss -tulpn` shows what is listening and where. Finding that a service only listens on `127.0.0.1` explains quite a few "the proxy can't reach it" cases.

## Before installing anything

On a machine where you can't or won't install packages, this is already there:

```bash
journalctl -p err -b --no-pager | tail -40   # errors since boot
ps aux --sort=-rss | head -11                # who uses the most memory
df -h; df -i                                 # space and inodes
```

Don't skip `df -i`. A directory with millions of small files exhausts the inodes, and the error says there's no space left even though `df -h` shows the disk half empty.

## If there are containers

From the host you see the processes, but not each container's memory limit. One that dies on hitting its limit may leave nothing in the application logs. Look for it in the kernel with `journalctl -k | grep -i "killed process"`.

To see them at a glance there is [`lazydocker`](https://github.com/jesseduffield/lazydocker), with logs, restart and a shell inside (`E`). `ctop` covers the resource side, but [its latest release is from 2022](https://github.com/bcicen/ctop/releases) and I wouldn't put it on a new server today. In Kubernetes, [`k9s`](https://k9scli.io/) saves a lot of `kubectl`: `l` opens a pod's logs and `p` those of the previous container, which are the ones that explain a `CrashLoopBackOff`.

If you want to look at a machine from outside, `glances -w` starts a web page on port 61208. Since [version 5](https://github.com/nicolargo/glances/releases/tag/v5.0.0) it only listens on the machine itself, so you reach it through an SSH tunnel. Earlier versions listen on every interface with no password: careful.

Whatever you have to diagnose twice, move into Prometheus. The terminal keeps no history and raises no alerts.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Read next

The key tables and the diagnosis diagram are on the [full documentation page](https://docs.frikiteam.es/en/doc/linux/tui_monitoring/). For history and alerts, the [observability stack](../monitoring/observability_stack.md).
