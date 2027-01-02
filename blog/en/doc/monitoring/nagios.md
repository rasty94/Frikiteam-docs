---
title: "Nagios on Debian 13: lock the web UI and write your first check in a file"
description: "Install Nagios Core from the Debian packages, put a password on it, watch a website and another machine's disk, and validate before reloading."
updated: 2026-12-26
---

You have three or four servers and want to know when something stops working. You are not after graphs or a database to look after. You want to open a file, read what is being checked and keep it in git.

Nagios Core has been doing that for more than twenty years. Its idea fits in one sentence: a plugin is a program that returns a code and a line of text. `0` is OK, `1` warning, `2` critical and `3` unknown. Nagios decides when to run it, how many times to retry and whom to tell.

If you need metric history or automatic discovery of devices, look at [Zabbix](zabbix.md) or [Prometheus](observability_stack.md) instead.

## Install from Debian

```bash
sudo apt install nagios4 monitoring-plugins nagios-nrpe-plugin apache2-utils
```

Debian 13 ships 4.4.6 with security patches from its team. Upstream is at [4.5.15](https://github.com/NagiosEnterprises/nagioscore/releases), but compiling it leaves the updates to you, so I would stay with the package.

## The password comes first

The package [ships with authentication turned off](https://sources.debian.org/src/nagios4/) and, to make up for it, Apache only lets private addresses in. Anyone on your network can look. Create a user:

```bash
sudo htdigest -c /etc/nagios4/htdigest.users Nagios4 nagiosadmin
sudo a2enmod auth_digest
```

In `/etc/apache2/conf-available/nagios4-cgi.conf`, inside the `DirectoryMatch`, replace the `Require ip` with this and delete the `<Files "cmd.cgi">` block, which carries a `Require all granted` and would leave that CGI open:

```apache
AuthDigestDomain "Nagios4"
AuthDigestProvider file
AuthUserFile "/etc/nagios4/htdigest.users"
AuthName "Nagios4"
AuthType Digest
<RequireAll>
    Require ip 127.0.0.0/8 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16
    Require valid-user
</RequireAll>
```

Then, in `/etc/nagios4/cgi.cfg`, turn authentication back on and grant the user its permissions:

```ini
use_authentication=1
authorized_for_system_information=nagiosadmin
authorized_for_configuration_information=nagiosadmin
authorized_for_system_commands=nagiosadmin
authorized_for_all_services=nagiosadmin
authorized_for_all_hosts=nagiosadmin
authorized_for_all_service_commands=nagiosadmin
authorized_for_all_host_commands=nagiosadmin
```

Reload with `sudo systemctl reload apache2` and open `http://servidor/nagios4/`. Even with a password, do not publish it on the internet: keep it behind a [VPN](../linux/wireguard.md).

## One server and its website

The configuration is made of objects in text files. With `use` you inherit from a template and declare only what changes. Create `/etc/nagios4/conf.d/web-01.cfg`:

```cfg
define host {
    use                 linux-server
    host_name           web-01
    alias               Web server
    address             192.0.2.21
}

define service {
    use                 generic-service
    host_name           web-01
    service_description HTTPS
    check_command       check_https_cert!example.com!14
}

define command {
    command_name        check_https_cert
    command_line        $USER1$/check_curl -H $ARG1$ -S --sni -C $ARG2$ --continue-after-certificate
}
```

The values separated by `!` reach the command as `$ARG1$` and `$ARG2$`. This one checks that the site answers and warns if the certificate has fewer than 14 days left; without `--continue-after-certificate`, `-C` would only look at the certificate. Old examples use `check_http`; on Debian 13 its replacement is `check_curl`.

Always validate before reloading:

```bash
sudo nagios4 -v /etc/nagios4/nagios.cfg
sudo systemctl reload nagios4
```

If there is an error, it tells you the file and line.

## The disk on the other machine

Disk or load can only be checked from inside. That is what NRPE is for, a small daemon that runs a closed list of commands when Nagios asks. On the monitored machine:

```bash
sudo apt install nagios-nrpe-server monitoring-plugins-basic
```

In `/etc/nagios/nrpe_local.cfg`, with your Nagios IP, and then restart `nagios-nrpe-server`:

```cfg
allowed_hosts=127.0.0.1,::1,192.0.2.10
command[check_root]=/usr/lib/nagios/plugins/check_disk -w 20% -c 10% -p /
```

And in the `web-01` file, on the server:

```cfg
define service {
    use                 generic-service
    host_name           web-01
    service_description Disk /
    check_command       check_nrpe!check_root
}
```

Leave `dont_blame_nrpe=0`. Turning it on lets arguments come from outside, and whoever impersonates your server could abuse that. Also filter port 5666 so that only Nagios can reach it.

## Making the alert arrive

Contacts live in `/etc/nagios4/objects/contacts.cfg` and the default notifications use `mail`, so the machine has to be able to send email. Nagios does not notify on the first failure: it retries before believing it. Once there is a switch in between, declare `parents` on your hosts and a network outage will not flood your inbox.

## Where to go next

The [full Nagios page](https://docs.frikiteam.es/en/doc/monitoring/nagios/) has the table of common errors and how to write your own plugin. If all you care about is whether your sites answer, [Uptime Kuma](uptime_kuma.md) is quicker to set up.
