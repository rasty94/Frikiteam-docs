---
title: "Add a server with no browser to NetBird and have it land in the right group"
description: "NetBird setup keys: one-off or reusable, with an assigned group, and what happens when you revoke them."
updated: 2026-12-26
---

Normal enrolment in NetBird is convenient: you run `netbird up`, the browser opens, you sign in and the machine is in. On a VPS you reach over SSH, in an automated install or in a container there is no browser and nobody there to click.

That is what [setup keys](https://docs.netbird.io/manage/peers/register-machines-using-setup-keys) are for. You create them in the panel, under *Settings → Setup Keys*, and the machine introduces itself with one.

## Which key to create

You decide three things before pressing the button.

The first is whether it is one-off or reusable. For a server you build by hand, one-off: if the key ends up in a shell history or a chat, it is no good to anyone. A reusable one makes sense when a script or Ansible enrols machines, and then it is a secret like any other and is stored as one.

The second is when it expires. The dialog suggests 7 days. You can leave the field empty so it never expires, which is exactly what I would avoid with a reusable key.

The third is the one that saves the most work: the assigned groups. If the key carries the `servers` group, everything registered with it joins that group straight away and inherits its access policies. It only affects new registrations; editing the key later does not move the machines already in.

There is also an *ephemeral peers* option, meant for containers and throwaway jobs: NetBird removes them once they have been offline for more than 10 minutes. Don't tick it for a server, or it will vanish after a long maintenance.

## On the server

```bash
curl -fsSL https://pkgs.netbird.io/install.sh | sh
```

Typing the key on the command line leaves it in the shell history. The client can read it from a file:

```bash
sudo install -m 600 /dev/null /root/netbird.key
sudoedit /root/netbird.key   # paste the key and save
sudo netbird up --setup-key-file /root/netbird.key
sudo rm /root/netbird.key
netbird status
```

If the management server is yours, add `--management-url https://netbird.example.com`. Without it, the client tries to register with NetBird's cloud.

In a container you use the `NB_SETUP_KEY` variable with the [`netbirdio/netbird`](https://docs.netbird.io/get-started/install/docker) image. Keep its state in a volume; otherwise every recreation is a new machine and uses up another registration.

## Revoking does not disconnect

This is the detail to have clear the day a key leaks. Revoking it, or letting it expire, prevents new registrations, but the machines already registered with it [stay connected](https://docs.netbird.io/manage/peers/register-machines-using-setup-keys). If you suspect somebody used it, review the peer list and delete the ones you don't recognise.

[Periodic session expiry](https://docs.netbird.io/manage/settings/enforce-periodic-user-authentication) does not affect them either, since it only applies to machines enrolled with an interactive sign-in. That is what you want on a server, and it also means the machine stays in until you take it out.

## The group only helps if policies use it

NetBird creates a [`Default` policy](https://docs.netbird.io/manage/access-control) that lets everything talk to everything. While it exists, putting the server in `servers` restricts nothing. Write the policies you need between groups, check that they work and then delete the default one. There is an [example that leaves SSH to administrators only](compare.md).

All of this comes from the documentation and the client's source code, without running it on a server.

The commands are checked against the documentation, but untested on a machine.

## Where to go next

- [Installation, startup and containers](https://docs.frikiteam.es/en/doc/networking/netbird/)
- [When the peer shows connected and does not answer](troubleshooting.md)
- [How to tell whether it goes direct or through a relay](tailscale_netbird_performance.md)
