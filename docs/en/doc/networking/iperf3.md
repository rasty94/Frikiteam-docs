---
title: "iperf3: actually measuring your home network"
description: "iperf3 on a home network: TCP and UDP, reverse and bidirectional tests, parallel streams, Wi-Fi and CPU limits, how to read the output, testing over a VPN and not leaving the server open."
keywords: "iperf3, bandwidth, throughput, wifi, udp, jitter, retransmissions, cpu, vpn, home network"
tags: ['networking', 'performance', 'benchmarks']
updated: 2027-01-02
difficulty: beginner
estimated_time: 15 min
category: Networking
status: published
last_reviewed: 2026-12-27
prerequisites:
  - "Two machines on the same network"
  - "A terminal and permission to install packages"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# iperf3: actually measuring your home network

## The problem

You copy a large file to the NAS and it runs at a fraction of what the router box advertises. The culprit could be the disk, the copy protocol, the cable, the Wi-Fi or the NAS itself. `iperf3` takes almost all of that out of the picture: it generates data in memory, sends it from one machine to another and counts how much arrives.

!!! note "What is and is not covered"
    This page is about using `iperf3` on a small network. The full method for comparing results (with `ping`, `mtr`, `ethtool` and `ss`) is in [Performance comparison](benchmarks.md), overlays in [Measuring Tailscale and NetBird](tailscale_netbird_performance.md) and packet sizes in [MTU and MSS](mtu_mss_values.md).

## 📋 Table of Contents

- [Installation and first test](#installation-and-first-test)
- [Both directions](#both-directions)
- [Parallel streams](#parallel-streams)
- [UDP: loss and jitter](#udp-loss-and-jitter)
- [How to read the output](#how-to-read-the-output)
- [Why Wi-Fi fools you](#why-wi-fi-fools-you)
- [When the limit is the CPU](#when-the-limit-is-the-cpu)
- [Over a VPN](#over-a-vpn)
- [Do not leave the server open](#do-not-leave-the-server-open)
- [Troubleshooting](#troubleshooting)
- [Good practices](#good-practices)
- [References](#references)

## Installation and first test

```bash
sudo apt install iperf3     # Debian and Ubuntu
sudo dnf install iperf3     # Fedora, RHEL and derivatives
brew install iperf3         # macOS with Homebrew
```

The Debian package asks whether you want to start it as a service. The default answer is no, and it is the right one.

Start the server on one end and the client on the other:

```bash
# On the server (example IP: 192.168.1.10)
iperf3 -s

# On the client
iperf3 -c 192.168.1.10
```

The test lasts 10 seconds, uses TCP and port 5201. `-t` changes the duration, `-p` the port (on both sides) and `-O 3` discards the first three seconds, while TCP is still ramping up.

Choose the server well: a machine connected **by cable** to the router or switch. If both ends are on Wi-Fi, you measure two radio links at once and will not know which one is slow.

## Both directions

By default the client sends and the server receives, so you are measuring the client's upload. Download is measured with `-R`, without moving the server:

```bash
iperf3 -c 192.168.1.10          # client -> server
iperf3 -c 192.168.1.10 -R       # server -> client
iperf3 -c 192.168.1.10 --bidir  # both at once
```

Do not assume both figures match. On Wi-Fi, with different transmit power and antennas on each side, asymmetry is common.

`--bidir` answers a different question: what happens when there is traffic in both directions at once, such as a backup uploading while someone watches video. On a link that is not full-duplex, each direction takes time away from the other. It only exists in recent versions; if `iperf3 --help` does not list it, upgrade.

## Parallel streams

`-P` opens several data connections at once:

```bash
iperf3 -c 192.168.1.10 -P 4
```

The figure that matters is the `[SUM]` line. If four streams give you noticeably more than one, the link was not full: a single TCP stream was falling short because of loss, window size or a saturated CPU core. If the total does not change, you were already at the ceiling.

Both figures are real. One stream resembles copying a file; several, many users or a program that downloads in chunks.

## UDP: loss and jitter

TCP resends what is lost and adjusts its pace. UDP does not: it sends at the rate you ask for and the receiver counts what arrived.

```bash
iperf3 -c 192.168.1.10 -u -b 50M
iperf3 -c 192.168.1.10 -u -b 50M -R
```

!!! warning "Without `-b`, UDP runs at 1 Mbit/s"
    That is the default. A UDP test without `-b` that reports 1 Mbit/s says nothing about your network.

With UDP the useful question is not "how much fits" but "can it sustain this rate without loss?". Put in `-b` the rate your application needs and look at loss and jitter. To find the limit, raise `-b` in steps until loss shoots up. `-b 0` removes the limit and can starve the rest of the network while the test runs.

If you combine `-b` with `-P`, the limit applies to each stream: `-b 50M -P 4` is 200 Mbit/s.

The control connection is still TCP, so the server firewall has to allow port 5201 on both TCP and UDP.

## How to read the output

Each line is an interval (one second by default, changed with `-i`). At the end comes the summary, with one line marked `sender` and another `receiver`.

| Column | What it is |
|---|---|
| `Interval` | Slice of the test, in seconds |
| `Transfer` | Data moved in that slice, in bytes (MBytes, GBytes) |
| `Bitrate` | Throughput, in bits per second (Mbits/sec, Gbits/sec) |
| `Retr` | TCP: segments retransmitted by the sender. Depends on its operating system |
| `Cwnd` | TCP: sender's congestion window in that interval |
| `Jitter` | UDP: variation in arrival time |
| `Lost/Total Datagrams` | UDP: datagrams lost out of those sent |

**Bytes and bits are not the same.** `Transfer` is in bytes and `Bitrate` in bits. To compare with what your file manager shows in MB/s, divide Mbit/s by 8. With `-f M` iperf3 reports throughput in MBytes/s.

**Stick to the `receiver` line.** It is what reached the other side. The `sender` one may include data that stayed in buffers.

**High `Retr` and a `Cwnd` going up and down** point to loss along the path. A few retransmissions are normal, because TCP looks for the limit by causing them. What is suspicious is a constant stream of them on a wired link that is not full.

To save or process results, `-J` outputs JSON:

```bash
iperf3 -c 192.168.1.10 -t 30 -J > cable-upload.json
iperf3 -c 192.168.1.10 --get-server-output   # appends what the server saw
```

## Why Wi-Fi fools you

The speed shown in the connection properties is the **link speed**: the modulation rate negotiated with the access point at that moment. It is not the throughput of your data, which is well below it.

There are several reasons. The air is a shared medium where only one station per channel transmits at a time, neighbours included. Every transmission carries headers, waits and acknowledgements. And the modulation changes on its own with the signal, so two steps can move the result.

```bash
iw dev wlan0 link    # Linux: signal and negotiated bitrate (replace wlan0 with your interface)
```

To measure it with some rigour:

1. Server wired, client on Wi-Fi.
2. Measure next to the access point and then where you actually use the device.
3. Test with and without `-R`.
4. Repeat several times, at different hours, with 30-second tests.

If the client reaches the access point through a repeater or a mesh without wired backhaul, that radio hop counts too.

## When the limit is the CPU

On fast links, or with modest hardware (an old NAS, an ARM board, a router), you may be measuring the processor rather than the network. `-V` adds the CPU usage of both ends to the summary:

```bash
iperf3 -c 192.168.1.10 -V
```

Meanwhile, watch usage **per core** with `htop` or `mpstat -P ALL 1`. One core at 100% with the rest idle is the sign.

The version matters. Since 3.16, iperf3 uses one thread per stream, so `-P 4` can spread across four cores. Earlier versions are single-threaded: parallel streams share a core there and the alternative is to run several client and server pairs on different ports. Check yours with `iperf3 --version` on both ends; Debian 12, for example, ships 3.12.

!!! tip "Do not measure against the router"
    If you run `iperf3` inside the router, its CPU generates and receives the traffic, which is not the path taken by packets that only pass through it. To measure the network that goes through it, put client and server on either side.

`-Z` uses *zero copy* sending and reduces CPU work on the sender.

## Over a VPN

It works the same, pointing at the server's IP **inside** the VPN:

```bash
iperf3 -s -B 100.64.0.10          # server: listens only on the VPN IP
iperf3 -c 100.64.0.10 -t 30       # client
iperf3 -c 100.64.0.10 -t 30 -R
```

Also measure the path without the VPN between the same machines, if there is one. A lone figure does not tell you what the tunnel costs.

Three things that change the result:

- **Encryption consumes CPU.** Watch both ends as in the previous section.
- **The path may not be the one you think.** In a mesh VPN, traffic may go direct or through a relay. How to check is in [Measuring Tailscale and NetBird](tailscale_netbird_performance.md).
- **The MTU is smaller.** If pings go through but transfers stall, review [MTU and MSS](mtu_mss_values.md). `-M` sets the TCP MSS to try it out.

From outside your home, the ceiling is usually your connection's upload: for someone downloading from your network, measure with `-R`.

## Do not leave the server open

A forgotten `iperf3 -s` lets anyone who reaches the port fill your link. Do not publish it on the internet or forward port 5201 on the router.

For a one-off test:

```bash
# Serves a single test and exits; if nobody shows up in 5 minutes, it exits too
iperf3 -s -1 --idle-timeout 300 -B 192.168.1.10
```

`-B` binds the server to a specific IP. Without it, it listens on all of them, including any public interface the machine has.

If the server has to stay running, also limit who can reach it (firewall) and how much they can ask for:

```bash
iperf3 -s -B 192.168.1.10 --server-max-duration 60 --server-bitrate-limit 1G
```

`--server-max-duration` only exists since iperf3 3.20: older versions will not start the server with that option, so drop it.

iperf3 also supports username and password authentication, if built with OpenSSL. The server needs an RSA key without a passphrase and a users file; the client, the public key:

```bash
openssl genrsa -out privada.pem 2048
openssl rsa -in privada.pem -outform PEM -pubout -out publica.pem
printf '%s' '{ana}cambia-esto' | sha256sum    # hash for user ana
echo "ana,EL_HASH" > usuarios.csv

iperf3 -s --rsa-private-key-path privada.pem --authorized-users-path usuarios.csv
iperf3 -c 192.168.1.10 --username ana --rsa-public-key-path publica.pem
```

Authentication controls who can launch tests. It does not encrypt the test data.

## Troubleshooting

| Symptom | Likely cause | What to do |
|---|---|---|
| `Connection refused` | No server listening on that IP or port | Check `-s`, `-p` and `-B` |
| The connection times out | A firewall drops the port | Open 5201 TCP (and UDP) only to your network |
| `the server is busy running a test` | The server handles one test at a time | Wait, or start another on a different port |
| UDP reports 1 Mbit/s | `-b` is missing | Set the rate |
| TCP works and UDP receives nothing | The firewall only allows TCP | Open UDP too |
| `--bidir` is not recognised | Old version | Upgrade both ends |
| Drops to almost zero after the first second | MTU or NIC offloads | Review [MTU and MSS](mtu_mss_values.md) and the [iperf3 FAQ](https://software.es.net/iperf/faq.html) |
| iperf3 is fine and file copies are not | The limit is the disk or the protocol | See [Network troubleshooting](troubleshooting.md) and measure the disk |

## Good practices

- **Change one thing between tests.** Cable, spot, channel or version, not all at once.
- **Same version on both ends** when you are going to compare.
- **Write down the conditions**: who was the server, direction, streams, cable or Wi-Fi.
- **Repeat** and keep the typical value, not the best one.
- **Shut down the server** when you finish.

## References

- [Official iperf3 page](https://software.es.net/iperf/)
- [Command-line options](https://software.es.net/iperf/invoking.html)
- [iperf3 FAQ](https://software.es.net/iperf/faq.html)
- [Performance comparison](benchmarks.md) · [MTU and MSS](mtu_mss_values.md)
- [Measuring Tailscale and NetBird](tailscale_netbird_performance.md) · [Network troubleshooting](troubleshooting.md)
