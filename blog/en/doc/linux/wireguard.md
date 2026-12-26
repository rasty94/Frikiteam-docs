---
title: "Get into your home from outside without publishing any panel: WireGuard by hand"
description: "Two key pairs, two files and one UDP port to reach Proxmox, Grafana or the NAS from outside. And where to look when there is no handshake."
updated: 2026-12-26
---

You are away and need to check something on the Proxmox at home. The quick way out is opening 8006 on the router, and from that minute you have an admin panel in front of the whole Internet.

With WireGuard you open a single UDP port that does not answer anyone without a key, and you reach everything from the inside. You need a Linux box running at home and a router that can forward that port to it. If your provider has you behind CG-NAT there is no port to forward, and you will be better off with [Tailscale](../networking/tailscale.md).

## The keys

WireGuard has no users or certificates. Each end has a private key, which never leaves its machine, and a public one you give to the other. Install it and generate the pair on both sides, the home server and the laptop:

```bash
sudo apt install wireguard
umask 077
wg genkey | tee privatekey | wg pubkey > publickey
```

## The home server

`/etc/wireguard/wg0.conf`:

```ini
[Interface]
Address = 10.100.0.1/24
ListenPort = 51820
PrivateKey = <SERVER_PRIVATE_KEY>

[Peer]
PublicKey = <LAPTOP_PUBLIC_KEY>
AllowedIPs = 10.100.0.2/32
```

Give it `600` permissions, since the key is inside. The `10.100.0.0/24` network is made up for the tunnel and must not match any network you are going to be on.

## The laptop

```ini
[Interface]
Address = 10.100.0.2/24
PrivateKey = <LAPTOP_PRIVATE_KEY>

[Peer]
PublicKey = <SERVER_PUBLIC_KEY>
Endpoint = vpn.example.com:51820
AllowedIPs = 10.100.0.0/24, 192.168.10.0/24
PersistentKeepalive = 25
```

`AllowedIPs` is where WireGuard clicks. It is both the tunnel's routing table and a filter: when sending it decides what goes through the VPN, and when receiving it drops whatever comes from an address not on the list. Here only the VPN network and your home network (`192.168.10.0/24`, use yours) go through the tunnel. Everything else leaves through whatever connection you are on.

`PersistentKeepalive` sends a packet every 25 seconds so the coffee shop's NAT does not forget the connection.

## Reaching the rest of the house

With the above you can talk to the server. To reach the other machines, the server has to forward packets:

```bash
echo 'net.ipv4.ip_forward = 1' | sudo tee /etc/sysctl.d/99-wireguard.conf
sudo sysctl --system
```

And the way back is still missing, which is what people forget most. The NAS receives something from `10.100.0.2` and does not know which way to answer. The clean fix is a static route on the router: `10.100.0.0/24` via the WireGuard server. If your router will not let you, the [documentation](https://docs.frikiteam.es/en/doc/linux/wireguard/) has the NAT alternative, which works but makes everything look like it comes from the server in your home logs.

Forward `51820/udp` on the router, open it in the server's firewall and bring the tunnel up on both ends. On the server, also enable it for reboots:

```bash
sudo wg-quick up wg0
sudo systemctl enable wg-quick@wg0   # server only
```

## If it does not connect

Test it from outside, on mobile data, because from your own wifi many routers mislead you. Then run `sudo wg show`.

If there is no *latest handshake*, packets are not arriving or the keys are crossed. Check that each side has the other's public key. With `sudo tcpdump -ni eth0 udp port 51820` on the server, using your interface, you will know whether anything arrives: if nothing does, it is the router or the firewall.

If there is a handshake but you reach nothing, look at `AllowedIPs` in both files and at the return route.

The day you lose the laptop, delete its `[Peer]` block and restart the interface. There is nothing else to revoke, which is why you want one key per device.

The files follow the [WireGuard quick start](https://www.wireguard.com/quickstart/) and the [`wg-quick` man page](https://manpages.debian.org/stable/wireguard-tools/wg-quick.8.en.html); they still need testing on a real network.

A caveat: the examples are checked against the documentation, but not tested end to end on a machine.

## Keep going

The [full WireGuard page](https://docs.frikiteam.es/en/doc/linux/wireguard/) covers the tunnel between two sites, DNS, MTU and more failures. If you would rather have something hand out the keys for you, see the [VPN overlay comparison](../networking/vpn_overlay_comparison.md).
