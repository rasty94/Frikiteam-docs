---
title: "Zabbix 8.0 en Debian 13: tu primer host vigilado y un aviso que llega"
description: "Instalar el servidor con PostgreSQL y Nginx, conectar un agente 2 cifrado en modo activo, aplicar la plantilla oficial y conseguir que te avise."
updated: 2026-12-26
---

Una docena de máquinas, un switch gestionable, un NAS. Un día se llena un disco y te enteras cuando ya no arranca un servicio. Mirar paneles no es un plan: necesitas que algo te escriba.

Zabbix junta en un sistema el agente, la base de datos, las alertas y las plantillas, y se configura desde la web. Lo elegiría cuando lo que vigilas son máquinas y equipos de red. Para aplicaciones que ya exponen métricas encaja mejor [Prometheus](observability_stack.md), y para saber solo si una web contesta, [Uptime Kuma](uptime_kuma.md).

Este recorrido llega hasta un host vigilado y un aviso en tu teléfono o tu correo. Los comandos no están probados en una máquina; se han contrastado con los paquetes y la documentación oficial.

## El servidor

Usa el repositorio de Zabbix, porque el de Debian va por detrás. La [8.0 es la LTS](https://www.zabbix.com/life_cycle_and_release_policy) actual.

```bash
wget https://repo.zabbix.com/zabbix/8.0/release/debian/pool/main/z/zabbix-release/zabbix-release_latest_8.0+debian13_all.deb
sudo dpkg -i zabbix-release_latest_8.0+debian13_all.deb
sudo apt update
sudo apt install zabbix-server-pgsql zabbix-frontend-php php8.4-pgsql \
  zabbix-nginx-conf zabbix-sql-scripts zabbix-agent2 postgresql
```

Crea la base y carga el esquema. Tarda un rato; si salen errores, lo habitual es haberlo cargado dos veces.

```bash
sudo -u postgres createuser --pwprompt zabbix
sudo -u postgres createdb -O zabbix zabbix
zcat /usr/share/zabbix/sql-scripts/postgresql/server.sql.gz | sudo -u zabbix psql zabbix
```

Pon la contraseña que elegiste en `DBPassword`, dentro de `/etc/zabbix/zabbix_server.conf`. En `/etc/zabbix/nginx.conf`, descomenta `listen` y `server_name`:

```nginx
server {
        listen          8080;
        server_name     zabbix.home.arpa;
        root    /usr/share/zabbix/ui;
        # ...
}
```

```bash
sudo systemctl restart zabbix-server zabbix-agent2 nginx php8.4-fpm
sudo systemctl enable zabbix-server zabbix-agent2 nginx php8.4-fpm
```

Abre el puerto 8080 en el navegador y sigue el asistente. El usuario inicial es `Admin` con contraseña `zabbix`. Cámbiala antes de hacer nada más, y no saques la consola a internet sin una VPN o similar: desde ahí se pueden ejecutar scripts en tus servidores.

## El agente en la máquina vigilada

Añade el mismo repositorio e instala `zabbix-agent2`. Usaría el modo activo: es el agente el que llama al servidor, así que solo tienes que abrir el 10051 en el servidor.

El tráfico va en claro por defecto. Genera una clave compartida y deja que la lea solo el agente:

```bash
openssl rand -hex 32 | sudo tee /etc/zabbix/zabbix_agent2.psk > /dev/null
sudo chown root:zabbix /etc/zabbix/zabbix_agent2.psk
sudo chmod 640 /etc/zabbix/zabbix_agent2.psk
```

En `/etc/zabbix/zabbix_agent2.conf`:

```ini
Server=192.0.2.10
ServerActive=192.0.2.10
Hostname=web-01
TLSConnect=psk
TLSAccept=psk
TLSPSKIdentity=web-01
TLSPSKFile=/etc/zabbix/zabbix_agent2.psk
```

Reinicia `zabbix-agent2`. El `Hostname` tiene que coincidir letra por letra con el que vas a escribir en la web, mayúsculas incluidas. Es el fallo más tonto y el más frecuente.

## Dar de alta el host

En la web, crea un host llamado `web-01`, asígnale un grupo y enlaza la plantilla `Linux by Zabbix agent active`. En la pestaña *Encryption*, marca PSK y repite la identidad y la clave.

Ya no tienes que crear nada a mano. La plantilla trae las medidas, los disparadores y el descubrimiento de discos e interfaces, así que vigilará `/var` sin que se lo digas. Los umbrales se ajustan con macros en el host, como `{$VFS.FS.PUSED.MAX.WARN}`. No edites la plantilla oficial: al actualizarla perderías los cambios.

Si más adelante quieres algo propio, un disparador es una expresión sobre lo recogido:

```text
avg(/web-01/system.cpu.util,10m)>90
```

Es decir, CPU por encima del 90 % de media durante diez minutos.

## El aviso

Aquí es donde mucha gente cree que Zabbix «no funciona»: ve el problema en pantalla y no recibe nada. Hacen falta tres piezas. El *media type* es el canal (correo, Telegram, un webhook), ya vienen muchos definidos en *Alerts → Media types*. El usuario necesita ese canal asignado, con las severidades que quiere recibir. Y una *acción* une los problemas con el usuario; comprueba que exista y esté habilitada.

Pruébalo parando el agente y esperando a que salte el problema de disponibilidad. Si aparece y no llega nada, *Reports → Action log* dice si se intentó enviar y qué error dio.

## Si el host sale en rojo o sin datos

Con agente activo, mira primero el `Hostname` y que la máquina llegue al 10051 del servidor. Después, la identidad y la clave PSK. Con comprobaciones pasivas, revisa que `Server=` incluya la IP del servidor y que este llegue al 10050.

Cuando tengas unos cuantos hosts, piensa en la base de datos, que crece con cada medida: intervalos más largos para lo que cambia despacio y menos días de histórico. Y haz copia de la base y de `/etc/zabbix/`.

## Para seguir

La [página completa de Zabbix](https://docs.frikiteam.es/doc/monitoring/zabbix/) cubre SNMP, proxies para otras sedes, descubrimiento y TimescaleDB. Antes de confiar en la copia de la base, haz un [simulacro de restauración](../backups/restore_drill.md).
