---
title: "UFW en un servidor Linux: el orden importa y Docker va por libre"
description: "Cómo dejar abierto solo lo necesario con UFW sin cortar tu propia sesión SSH, y por qué los puertos publicados por Docker no le hacen caso."
updated: 2026-12-26
---

Levantas un servidor, instalas una base de datos para probar algo y semanas después descubres que lleva todo ese tiempo escuchando hacia internet. Nadie la abrió a propósito: es que nadie la cerró.

Un cortafuegos en el propio servidor da la vuelta a la situación. Todo lo que entra queda cerrado y tú abres lo que necesitas. En Ubuntu y Debian la forma cómoda de hacerlo es UFW.

## Antes de nada, mira qué escucha

```bash
sudo ss -tulnp
```

Cada línea es un puerto abierto y el programa que hay detrás. Lo que aparezca en `0.0.0.0` o `[::]` atiende en todas las interfaces. Si algo solo lo usa la propia máquina, lo mejor es configurarlo para que escuche en `127.0.0.1` y ni siquiera depender del cortafuegos.

## Primero las reglas, después encenderlo

```bash
sudo apt install ufw
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow ssh
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
sudo ufw status verbose
```

El `enable` va al final a propósito. UFW deniega la entrada por defecto, así que si lo enciendes por SSH antes de permitir SSH, la siguiente conexión ya no entra. Si tu SSH está en otro puerto, permite ese número, porque `allow ssh` solo abre el 22.

Cuando hayas terminado, abre una segunda sesión sin cerrar la primera. Si no entra, todavía puedes arreglarlo.

Si tienes una IP fija, o una VPN, puedes apretar más y aceptar SSH solo desde ahí:

```bash
sudo ufw allow from 192.168.1.100 to any port 22 proto tcp
```

Acuérdate de borrar después la regla general (`sudo ufw delete allow ssh`), o la restricción no sirve de nada. Si SSH tiene que estar abierto a cualquiera, `sudo ufw limit ssh` frena a quien lo intenta demasiadas veces seguidas.

## El agujero de Docker

Aquí es donde más gente se confía. Publicas un contenedor con `-p 8080:80`, ves que UFW no tiene ninguna regla para el 8080 y das por hecho que está cerrado. No lo está. Docker escribe sus propias reglas y [el tráfico hacia un puerto publicado se desvía antes de llegar a las de UFW](https://docs.docker.com/engine/network/packet-filtering-firewalls/). Ni un `ufw deny 8080` lo para.

Lo más sencillo es no publicar hacia fuera lo que no deba verse desde fuera:

```bash
docker run -d -p 127.0.0.1:8080:80 nginx
```

Delante pones un proxy inverso que atienda en el 443 y hable con ese puerto local. En versiones de Docker anteriores a la 28.0.0, [otros equipos de la misma red local podían llegar](https://docs.docker.com/engine/network/port-publishing/) a un puerto publicado así, de modo que conviene tenerlo actualizado. Si necesitas filtrar por origen un puerto que sí es público, Docker reserva para eso la cadena `DOCKER-USER`.

## Cuándo no usaría UFW

Para un servidor suelto con cuatro reglas, UFW basta. Si la máquina hace de router, o necesitas conjuntos de direcciones y reglas que se lean como un fichero, escribiría directamente en nftables. Ten presente entonces que una regla final que lo tira todo también se lleva el ICMPv6, y sin él IPv6 deja de funcionar. En cualquier caso, elige una sola herramienta por máquina.

Un detector de intrusiones como Suricata o Zeek es otra capa distinta: observa el tráfico que has dejado pasar. Lo pondría después de tener los puertos en orden y alguien que vaya a leer las alertas.

Comandos contrastados con la documentación y sin probar en una máquina. La primera vez, hazlo donde tengas consola además de SSH.

## Para seguir

Si quieres que además se bloquee solo a quien insiste, sigue con [nftables y fail2ban](nftables_fail2ban.md). Las reglas con iptables y nftables, Suricata, Zeek y las NetworkPolicy de Kubernetes están en la [página de firewall de la documentación](https://docs.frikiteam.es/doc/cybersecurity/firewall_red/).
