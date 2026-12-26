---
title: "Reach your whole home network with Tailscale on a single machine"
description: "A subnet router to get to the printer, the NAS or the router from outside, with the three steps that are usually missing when nothing answers."
updated: 2026-12-26
---

You're away and you need to get into your home router's panel, or print something, or open the web page of a device that has been plugged in for years. You can't install a VPN on any of them. On the mini PC sitting next to them, you can.

Tailscale calls that a *subnet router*: a machine on your network that joins your tailnet (your private network in Tailscale) and announces that the rest can be reached through it. Setting it up is short, but the steps live in different places and, if you skip one, nothing answers at all.

## On the machine that stays at home

Install Tailscale and register it. The second command gives you a link to sign in:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

To forward other people's traffic, the kernel needs IP forwarding enabled:

```bash
echo 'net.ipv4.ip_forward = 1' | sudo tee -a /etc/sysctl.d/99-tailscale.conf
echo 'net.ipv6.conf.all.forwarding = 1' | sudo tee -a /etc/sysctl.d/99-tailscale.conf
sudo sysctl -p /etc/sysctl.d/99-tailscale.conf
```

With that the machine can route, so check what your firewall does with forwarded traffic. The [subnet router guide](https://tailscale.com/docs/features/subnet-routers) recommends denying it by default and, if you use `firewalld`, asks you to enable masquerading.

Now advertise your network. Replace the range with yours:

```bash
sudo tailscale set --advertise-routes=192.168.10.0/24
```

## In the panel

Advertising isn't enough. The route stays pending until you approve it in the admin console: under *Machines*, find the machine, which will show the subnets badge, review its routes and enable them.

While you're there, disable its key expiry. By default keys [expire after 180 days](https://tailscale.com/docs/features/access-control/key-expiry) and you have to sign in again. On your laptop that's a minor nuisance. On the front door to your home it means finding out while you're far away.

## On the device you connect from

Windows, macOS and phones use the routes right away. Linux doesn't: by default it only sees Tailscale addresses, and you have to tell it to accept subnets.

```bash
sudo tailscale set --accept-routes
```

Test from outside your home, for instance over mobile data, against the local IP of a device: `ping 192.168.10.1`. Testing from your home wifi proves nothing, because you would get there without a VPN.

One catch that has nothing to do with Tailscale: if the network you're on uses the same range as yours, very easy with `192.168.1.0/24`, your device doesn't know which of the two you mean. If you get to choose, use an uncommon range at home.

## Who gets through

A new tailnet lets every device talk to everything. If you share it with other people, you have just given them your entire local network. Before inviting anyone, restrict in the policy who can reach that range. The [same rule written for the three usual meshes](compare.md) is a good starting point.

## Don't confuse it with an exit node

The subnet router gives access to one particular network. The [exit node](https://tailscale.com/docs/features/exit-nodes) sends **all** your internet traffic out through the machine at home, which is what you want on a hotel wifi. It is advertised in a similar way, with IP forwarding already enabled:

```bash
sudo tailscale set --advertise-exit-node
```

It is also approved in the panel, and each client chooses when to use it. On Linux it is `sudo tailscale set --exit-node=<exit-node-ip>`, and you remove it by leaving the value empty.

The commands come from the official documentation and are untested on a machine.

## Where to go next

- [Installation and its options, containers included](https://docs.frikiteam.es/en/doc/networking/tailscale/)
- [When it shows connected and you still can't get there](troubleshooting.md)
- [Tailscale, NetBird or ZeroTier: who runs your network](vpn_overlay_comparison.md)
