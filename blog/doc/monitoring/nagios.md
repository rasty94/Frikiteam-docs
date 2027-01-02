---
title: "Nagios en Debian 13: cierra la web y escribe tu primer chequeo en un fichero"
description: "Instalar Nagios Core desde los paquetes de Debian, ponerle contraseña, vigilar una web y el disco de otra máquina, y validar antes de recargar."
updated: 2026-12-26
---

Tienes tres o cuatro servidores y quieres saber cuándo algo deja de funcionar. No buscas gráficas ni una base de datos que cuidar. Quieres poder abrir un fichero, leer qué se comprueba y guardarlo en git.

Nagios Core lleva más de veinte años haciendo eso. Su idea cabe en una frase: un plugin es un programa que devuelve un código y una línea de texto. `0` es correcto, `1` aviso, `2` crítico y `3` desconocido. Nagios decide cuándo ejecutarlo, cuántas veces reintentar y a quién avisar.

Si necesitas histórico de métricas o descubrir equipos solo, mejor mira [Zabbix](zabbix.md) o [Prometheus](observability_stack.md).

## Instalar desde Debian

```bash
sudo apt install nagios4 monitoring-plugins nagios-nrpe-plugin apache2-utils
```

Debian 13 trae la 4.4.6 con parches de seguridad de su equipo. El proyecto va por la [4.5.15](https://github.com/NagiosEnterprises/nagioscore/releases), pero compilarla te deja las actualizaciones a ti, así que yo me quedaría con el paquete.

## Antes de nada, la contraseña

El paquete [viene con la autenticación desactivada](https://sources.debian.org/src/nagios4/) y, a cambio, Apache solo deja entrar desde direcciones privadas. Cualquiera de tu red puede mirar. Crea un usuario:

```bash
sudo htdigest -c /etc/nagios4/htdigest.users Nagios4 nagiosadmin
sudo a2enmod auth_digest
```

En `/etc/apache2/conf-available/nagios4-cgi.conf`, dentro del `DirectoryMatch`, cambia el `Require ip` por esto y borra el bloque `<Files "cmd.cgi">`, que trae un `Require all granted` y dejaría ese CGI abierto:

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

Luego, en `/etc/nagios4/cgi.cfg`, vuelve a encender la autenticación y da permisos al usuario:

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

Recarga con `sudo systemctl reload apache2` y entra en `http://servidor/nagios4/`. Aun con contraseña, no la publiques en internet: déjala detrás de una [VPN](../linux/wireguard.md).

## Un servidor y su web

La configuración son objetos en ficheros de texto. Con `use` heredas de una plantilla y solo declaras lo que cambia. Crea `/etc/nagios4/conf.d/web-01.cfg`:

```cfg
define host {
    use                 linux-server
    host_name           web-01
    alias               Servidor web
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

Los valores separados por `!` llegan al comando como `$ARG1$` y `$ARG2$`. Este comprueba que la web responde y avisa si al certificado le quedan menos de 14 días; sin `--continue-after-certificate`, con `-C` solo miraría el certificado. Si copias ejemplos antiguos verás `check_http`; en Debian 13 su sustituto es `check_curl`.

Valida siempre antes de recargar:

```bash
sudo nagios4 -v /etc/nagios4/nagios.cfg
sudo systemctl reload nagios4
```

Si hay un error, te dice fichero y línea.

## El disco de la otra máquina

El disco o la carga solo se pueden mirar desde dentro. Para eso está NRPE, un demonio pequeño que ejecuta una lista cerrada de comandos cuando Nagios se lo pide. En la máquina vigilada:

```bash
sudo apt install nagios-nrpe-server monitoring-plugins-basic
```

En `/etc/nagios/nrpe_local.cfg`, con la IP de tu Nagios, y después reinicia `nagios-nrpe-server`:

```cfg
allowed_hosts=127.0.0.1,::1,192.0.2.10
command[check_root]=/usr/lib/nagios/plugins/check_disk -w 20% -c 10% -p /
```

Y en el fichero de `web-01`, en el servidor:

```cfg
define service {
    use                 generic-service
    host_name           web-01
    service_description Disco /
    check_command       check_nrpe!check_root
}
```

Deja `dont_blame_nrpe=0`. Activarlo permite mandar argumentos desde fuera, y quien suplante a tu servidor podría aprovecharlo. Filtra también el puerto 5666 para que solo llegue Nagios.

## Que el aviso llegue

Los contactos están en `/etc/nagios4/objects/contacts.cfg` y los avisos por defecto usan `mail`, así que la máquina tiene que poder enviar correo. Nagios no notifica al primer fallo: reintenta antes de darlo por bueno. Cuando pongas un switch de por medio, declara `parents` en los hosts y una caída de red no te llenará el buzón.

## Para seguir

La [página completa de Nagios](https://docs.frikiteam.es/doc/monitoring/nagios/) tiene la tabla de errores habituales y cómo escribir un plugin propio. Si solo te importa si las webs responden, [Uptime Kuma](uptime_kuma.md) es más corto de montar.
