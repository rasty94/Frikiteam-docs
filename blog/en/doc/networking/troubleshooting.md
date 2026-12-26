---
title: "The VPN says \"connected\" and you can't get there: where to look"
description: "Firewalls, names, MTU, overlapping routes and boot. Each symptom points to a different place."
updated: 2026-12-26
---

The panel shows both machines in green and still SSH won't get in, or it gets in and hangs, or it worked until you rebooted. "Connected" only says that the agent talks to the network. Whatever is failing is somewhere else, and the symptom tells you where.

## Nothing answers

Start with the address the VPN gives the other machine, with no names involved:

```bash
ping <peer-ip>
nc -vz <peer-ip> 22
```

In Tailscale, `tailscale ping <peer>` is a very good clue: if it answers and a normal `ping` doesn't, [the tunnel works](https://tailscale.com/docs/reference/tailscale-cli) and something is dropping packets at one end, either the system firewall or the tailnet's access rules. Check both: `sudo nft list ruleset` (or `ufw status`) on the destination, and the policy in the panel.

If not even that answers, look at `tailscale status` or `netbird status -d`, and turn off any other VPN you have running. Two at once fight over the routes and produce failures that make no sense.

## The IP works and the name doesn't

Then the network is fine and the problem is DNS. `resolvectl status` tells you which server is resolving on each interface. Check that the client is allowed to manage DNS and that the name you type is the one the network publishes.

## It connects, but hangs when moving data

SSH opens and freezes when listing a large directory; a web page half loads. Small things get through and big ones don't, so suspect the MTU:

```bash
ping -M do -s 1252 -c 3 <peer-ip>
ip link show
```

1252 is what fits in a 1280 tunnel, which is the starting value in Tailscale and NetBird. If it fails, the path underneath takes even less; lower the size until it gets through and adjust the VPN interface's MTU with `ip link set dev <interface> mtu <value>`. ZeroTier starts from a larger MTU, so there is more room to lower it there. How to do the sums is in [MTU and MSS](mtu_mss_values.md).

## You reach the machine, but not the network behind it

Ask the kernel which way it intends to go:

```bash
ip route get 192.168.10.1
```

If it answers with your home or wifi interface instead of the VPN one, either the route hasn't arrived or the network you are on uses the same range. The former is usually a route not approved in the panel or a Linux Tailscale client that doesn't accept it ([how to set it up](tailscale.md)). The latter is fixed by changing one of the two ranges.

## It worked until the reboot

```bash
systemctl is-enabled tailscaled    # or netbird, or zerotier-one
journalctl -u tailscaled -b
```

If the service isn't enabled, `sudo systemctl enable --now` and done. If it starts before there is a network and doesn't recover by itself, run `sudo systemctl edit tailscaled` and add:

```ini
[Unit]
After=network-online.target
Wants=network-online.target
```

`After` sets the order and `Wants` makes the system try to reach that point; you need both. Even so, [`network-online.target`](https://systemd.io/NETWORK_ONLINE/) doesn't guarantee there is internet, only that the local network is configured.

If the machine is remote and you are going to touch the VPN you came in through, have another door ready. The commands here are not tested on a particular machine.

## Where to go next

- [The checklist in the documentation](https://docs.frikiteam.es/en/doc/networking/troubleshooting/)
- [When the problem is speed](benchmarks.md)
