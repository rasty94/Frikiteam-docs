---
title: "Moving from OpenVPN or IPsec to a mesh with both networks running"
description: "How to migrate in phases to WireGuard or ZeroTier, keeping the old VPN until the new one answers, and the mistakes that leave people without access"
updated: 2026-12-26
---

Everyone comes in through the same OpenVPN server. Each new user means new certificates, each subnet change means routes to edit and, when that box has a bad day, so does the whole company. A mesh sounds good: nodes talk to each other and the concentrator stops being the mandatory stop.

Installing WireGuard takes little. The delicate part is changing the way into some machines through that very way in.

## Before installing anything

List who uses the current VPN and what for. The forgotten ones tend to be the connections that are not people: the backup that comes in at night, monitoring, the supplier with an IPsec tunnel. Also write down how long a `ping` takes today and what `iperf3` gives between the ends that matter, because without that measurement you will not be able to say later whether things improved.

Then you have to choose. With WireGuard you have control and everything is configured by hand: each new machine is a change on the other peers, and WireGuard has no users, only public keys. For a handful of servers that hardly change, I think it is the clean option. If people come and go and you want them to sign in with your identity provider, ZeroTier has a controller that manages it and supports [SSO over OIDC](https://docs.zerotier.com/sso).

## Both at once

The rule for the whole migration is that the old VPN stays on while you build the new one. The mesh uses its own address range, coexists without trouble and users notice nothing.

A first peer on the server:

```bash
sudo apt install -y wireguard
sudo sh -c 'umask 077; wg genkey | tee /etc/wireguard/privatekey | wg pubkey > /etc/wireguard/publickey'
```

And the configuration, in `/etc/wireguard/wg0.conf`, which must also be readable by root only:

```ini
[Interface]
PrivateKey = <SERVER_PRIVATE_KEY>
Address = 10.0.0.1/24
ListenPort = 51820

[Peer]
PublicKey = <CLIENT_PUBLIC_KEY>
AllowedIPs = 10.0.0.2/32
```

Bring it up with `sudo systemctl enable --now wg-quick@wg0`. If the machine is behind NAT and has to receive connections, add [`PersistentKeepalive = 25`](https://www.wireguard.com/quickstart/) to its peer.

With ZeroTier you install the agent and run `zerotier-cli join <NETWORK_ID>`. Watch out for the `allowDefault` option that shows up in many recipes: it lets [all of the machine's traffic leave through the network](https://docs.zerotier.com/cli). On a server you reach by its public IP, it is a good way to lose your session. Leave it as it comes unless you know you want that.

## Move, check and only then switch off

Migrate in groups, starting with the one that can complain without consequences. For every service they used over the old VPN, try it through the mesh address: SSH, the database, the intranet. A `ping` that answers does not guarantee the port is open in the firewall for the new interface.

When a group has gone a few days without incidents, move the next. If something fails and connections come and go, look at the last handshake with `sudo wg show` and test the MTU. Inside a tunnel with MTU 1420, the unfragmented ping that must get through is 1392 bytes:

```bash
ping -M do -s 1392 10.0.0.2
```

The final cutover has an order that cannot change: copy the old configurations, check that the machines answer over the mesh and, only if they do, switch off OpenVPN or IPsec.

```bash
ping -c 3 10.0.0.2 && sudo systemctl disable --now openvpn@server
```

Many migration scripts do the opposite: they stop the old, bring up the new and check at the end. If the new one does not come up, you no longer have a way in to fix it. Run it from a console, or over a path that does not depend on the VPN you are about to switch off, and write down the rollback command before you start.

Do not uninstall the old one that day. Switched off and with its configuration intact, it comes back with a `systemctl enable --now`.

The commands come from the documentation and have not been tested end to end: run them on a test machine first.

## Keep going

- [The full phased plan, with scripts and alerts](https://docs.frikiteam.es/en/doc/networking/vpn_to_mesh_migration/)
- [WireGuard on Linux](../linux/wireguard.md)
- [ZeroTier: installation and configuration](zerotier.md)
