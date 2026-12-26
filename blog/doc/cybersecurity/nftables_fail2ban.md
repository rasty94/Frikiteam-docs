---
title: "nftables y fail2ban: cierra el paso sin dejarte fuera"
description: "Un firewall que solo deja entrar lo necesario, una red de seguridad para no perder el SSH y una jail de fail2ban que de verdad esté mirando."
updated: 2026-12-26
---

Abres el SSH a Internet y los intentos de entrar no tardan en aparecer en los logs. El firewall no puede pararlos todos, porque ese puerto lo necesitas abierto. fail2ban solo tampoco basta: actúa sobre lo que ya ha llegado.

Cada uno hace una mitad. nftables decide qué puede llegar y fail2ban quién deja de poder. Lo difícil es que encajen, y que al montarlo no te quedes fuera de tu propio servidor.

## Qué entra

Todo el ruleset es un fichero, `/etc/nftables.conf`, que se carga de una vez. Este deja pasar la web a cualquiera y el SSH:

```nft
#!/usr/sbin/nft -f
flush ruleset

table inet filter {
    chain input {
        type filter hook input priority filter; policy drop;

        ct state established,related accept
        ct state invalid drop
        iif lo accept

        ip protocol icmp icmp type { echo-request, destination-unreachable, time-exceeded } accept
        ip6 nexthdr icmpv6 accept

        tcp dport { 22, 80, 443 } accept
    }

    chain forward { type filter hook forward priority filter; policy drop; }
    chain output  { type filter hook output priority filter; policy accept; }
}
```

> `flush ruleset` borra todas las tablas, no solo la tuya. En un servidor con Docker se lleva sus reglas, y la cadena `forward` con `drop` corta el tráfico de los contenedores. Este ejemplo es para una máquina sin ellos.

`policy drop` significa que lo que no está escrito no pasa. La regla de `established` va primero porque es la que evalúa casi todos los paquetes. Y no bloquees ICMP entero: sin `destination-unreachable` se rompe el descubrimiento de MTU y las conexiones se cuelgan [al mover paquetes grandes](../networking/mtu_mss_values.md).

Si puedes entrar solo desde tu LAN o tu VPN, mejor: quita el 22 de esa lista y añade `ip saddr { 192.168.1.0/24, 10.8.0.0/24 } tcp dport 22 accept` con tus redes.

## Aplicarlo sin quedarte fuera

Cargar por SSH un firewall que no permite tu SSH es el error clásico. Antes de aplicar, programa la marcha atrás:

```bash
sudo nft -c -f /etc/nftables.conf     # valida sin aplicar

(echo 'flush ruleset'; sudo nft list ruleset) | sudo tee /root/nft-backup.conf >/dev/null
sudo systemd-run --on-active=120 --timer-property=AccuracySec=1s \
  --unit=nft-vuelta-atras nft -f /root/nft-backup.conf

sudo nft -f /etc/nftables.conf
```

Ahora abre una sesión SSH nueva. La que ya tenías sigue viva aunque las reglas estén mal, así que no prueba nada. Si la nueva entra, cancela la restauración y deja el servicio activado para el próximo arranque:

```bash
sudo systemctl stop nft-vuelta-atras.timer
sudo systemctl enable nftables
```

Si no entra, espera dos minutos y vuelve el ruleset anterior.

## Quién deja de entrar

Aquí es donde las guías antiguas fallan. Pon esto en `/etc/fail2ban/jail.local`:

```ini
[DEFAULT]
backend            = systemd
banaction          = nftables
banaction_allports = nftables[type=allports]
bantime  = 1h
findtime = 10m
maxretry = 5
ignoreip = 127.0.0.1/8 ::1 192.168.1.0/24

[sshd]
enabled = true
mode    = aggressive

[recidive]
enabled  = true
backend  = auto
logpath  = /var/log/fail2ban.log
bantime  = 1w
findtime = 1d
maxretry = 3
```

`backend = systemd` hace que lea el journal. Desde Debian 12 no se instala rsyslog por defecto, y una jail que busque `/var/log/auth.log` impide que fail2ban arranque. `banaction` mete los baneos en nftables y no en la capa de compatibilidad de iptables. En `ignoreip` pon tu red de administración antes de nada.

`recidive` castiga a quien vuelve: tres baneos en un día y fuera una semana de todos los puertos. Lleva `backend = auto` porque lee un fichero. Si hereda `systemd`, [ignora `logpath`](https://github.com/fail2ban/fail2ban/blob/1.1.0/fail2ban/client/jailreader.py) y mira un journal donde, con la configuración por defecto, no están los baneos.

## Comprueba que está mirando

Que el servicio esté en verde no basta.

```bash
sudo fail2ban-client status sshd
sudo nft list table inet f2b-table
sudo fail2ban-client set sshd unbanip 203.0.113.7
```

El primero enseña los fallos detectados. Si tras horas expuesto a Internet el total sigue en 0, la jail no está leyendo nada. El segundo, los baneos vistos desde el firewall (la tabla aparece con el primero). El tercero es para cuando el baneado eres tú o un compañero con mala memoria. Si recargas nftables, reinicia después fail2ban: tu `flush ruleset` también borra su tabla.

Y lo que de verdad quita de en medio los ataques de contraseña es [no permitir contraseñas en SSH](../linux/ssh_security.md). Con claves, fail2ban se queda en reducir ruido.

Configuración contrastada con la documentación y el código de fail2ban 1.1, sin probar en una máquina para este artículo: la marcha atrás de dos minutos no es opcional.

## Para seguir

Sets con caducidad, filtros para tus propios servicios y una tabla de averías están en la [página completa de la documentación](https://docs.frikiteam.es/doc/cybersecurity/nftables_fail2ban/). Si todavía dudas entre UFW, iptables y nftables, mira [firewall de red](firewall_red.md).
