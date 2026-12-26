---
title: "Qué está escuchando en tu servidor y qué puertos deberías cerrar"
description: "Cómo saber qué programa ocupa cada puerto, comprobar qué se ve desde fuera y cerrar lo que sobra, sin aprenderte una tabla de memoria."
updated: 2026-12-26
---

Instalas tres o cuatro servicios en una máquina, pasan unos meses y un día miras qué puertos tiene abiertos. Aparecen números que no recuerdas haber abierto. Antes de cerrar nada necesitas saber qué hay detrás de cada uno.

## Pregunta a la máquina

Una tabla de puertos te dice lo que se suele poner en cada número. Tu servidor te dice lo que hay de verdad:

```bash
sudo ss -tulpn
```

Salen los puertos TCP y UDP en escucha, con el proceso que los tiene. Sin `sudo` puede que no veas el nombre de los procesos ajenos.

Fíjate en la dirección local. `127.0.0.1:5432` solo atiende a la propia máquina. `0.0.0.0:5432` o `[::]:5432` atienden por cualquier interfaz, y esos son los que hay que justificar uno a uno.

## Ponle nombre al número

Los que más vas a encontrar son 22 (SSH), 53 (DNS), 80 y 443 (web), 3306 (MySQL), 5432 (PostgreSQL) y 6379 (Redis). Para el resto, tu sistema ya trae una lista:

```bash
grep -w '9090/tcp' /etc/services
```

El [registro de IANA](https://www.iana.org/assignments/service-names-port-numbers/service-names-port-numbers.xhtml) es la referencia oficial. Ni uno ni otro garantizan nada: cualquier programa puede escuchar en cualquier puerto libre. Si el nombre no cuadra con lo que dice `ss`, manda `ss`.

## Míralo desde fuera

Que un servicio escuche no significa que se pueda llegar a él, porque en medio puede haber un cortafuegos. Compruébalo desde otro equipo, y solo contra máquinas que sean tuyas o para las que tengas permiso:

```bash
nmap -p- servidor.example.com
sudo nmap -sU -p 53,123,161 servidor.example.com
```

El primero recorre todos los puertos TCP. El segundo prueba unos pocos UDP, que van más lentos y dan resultados más ambiguos.

## Qué cerrar

Lo primero son los protocolos que mandan las credenciales en claro, como Telnet (23) y FTP (21). Sustitúyelos por SSH y SFTP. Después, lo que no tiene por qué verse desde internet: bases de datos, Redis, RDP (3389), VNC (5900) y el API de Docker sin TLS (2375), que entrega el control del host a quien llegue a él. Si necesitas entrar a alguno desde fuera, hazlo por una VPN o un túnel SSH.

Con UFW, el orden importa. Permite SSH antes de activar el cortafuegos, o la sesión remota puede ser la última:

```bash
sudo ufw allow 22/tcp
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

Si SSH está en otro puerto, pon ese.

## La trampa de Docker

Puedes tener UFW activo y el puerto de un contenedor abierto a todo el mundo. Docker [desvía ese tráfico antes de que pase por las reglas de UFW](https://docs.docker.com/engine/network/packet-filtering-firewalls/), así que no sirve de nada no haberlo permitido. Si el servicio solo lo usa la propia máquina, publícalo en la dirección local:

```bash
docker run -d -p 127.0.0.1:5432:5432 -e POSTGRES_PASSWORD=cambia-esto postgres
```

Y si solo lo usan otros contenedores, no publiques el puerto: basta con que compartan red.

Cuando termines, repite el escaneo desde fuera. Es la única forma de saber que has cerrado lo que creías. Los comandos están contrastados con la documentación y sin probar en una máquina concreta.

## Para seguir

Para montar las reglas con más control, mira [nftables y fail2ban](../cybersecurity/nftables_fail2ban.md). Las tablas completas de puertos por tipo de servicio están en la [página de puertos comunes de la documentación](https://docs.frikiteam.es/doc/networking/tablas_puertos_comunes/).
