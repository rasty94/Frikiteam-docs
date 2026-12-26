---
title: "Un router MikroTik virtual sin dejar la gestión abierta a internet"
description: "Qué te da MikroTik CHR, cuánto cuesta cuando 1 Mbit/s se queda corto y una configuración base de RouterOS v7 para una WAN y una LAN."
updated: 2026-12-26
---

Necesitas un router virtual que hable BGP u OSPF, con túneles WireGuard y poco más de medio giga de RAM. MikroTik Cloud Hosted Router (CHR) es RouterOS preparado para ejecutarse en un hipervisor o en la nube, con las mismas funciones de red que sus equipos físicos.

Si lo que buscas es un cortafuegos de oficina que se maneje con comodidad desde la web, miraría antes [OPNsense](vrouter_opnsense.md). CHR brilla cuando lo importante es enrutar y no te asusta la consola.

## El detalle que parece una avería

CHR arranca gratis y sin fecha de caducidad, pero en ese nivel cada interfaz [envía como mucho 1 Mbit/s](https://manual.mikrotik.com/docs/getting-started/routeros-licensing/chr/chr-licensing/). La recepción no se limita. Es fácil acabar culpando al hipervisor.

Para aprender o montar un laboratorio de BGP sobra. Para tráfico real hay tres licencias perpetuas, que a 26 de diciembre de 2026 cuestan 45 dólares (P1, hasta 1 Gbit/s), 95 (P10, hasta 10 Gbit/s) y 250 (P-Unlimited). Hay además una prueba de 60 días. Si se te pasa sin comprar, el router sigue funcionando, pero ya no puedes actualizar RouterOS.

## La máquina

No hay instalador: descargas la imagen de disco, la asocias a una máquina virtual y arrancas. Con `virtio` en las interfaces y 512 MB de RAM tienes de sobra para empezar; las tablas BGP completas piden varios gigas.

## Una WAN, una LAN y todo lo demás cerrado

Haz esto desde la consola del hipervisor. El usuario inicial es `admin` sin contraseña, y si estás conectado por la WAN, estas reglas te van a echar. El ejemplo usa `ether1` como WAN y `ether2` como LAN; si tu proveedor entrega la IP por DHCP, sáltate la dirección y la ruta de la WAN.

```text
/system/identity/set name=chr-edge-01
/user/set admin password="CAMBIA-ESTA-CLAVE-LARGA"

/ip/address/add address=203.0.113.10/24 interface=ether1 comment="WAN"
/ip/address/add address=10.10.20.1/24 interface=ether2 comment="LAN"
/ip/route/add dst-address=0.0.0.0/0 gateway=203.0.113.1

/ip/service/disable telnet,ftp,www,api,api-ssl
/ip/service/set ssh address=10.10.20.0/24
/ip/service/set winbox address=10.10.20.0/24

/ip/firewall/filter/add chain=input connection-state=established,related action=accept
/ip/firewall/filter/add chain=input in-interface=ether2 action=accept comment="Gestion desde la LAN"
/ip/firewall/filter/add chain=input action=drop comment="Resto hacia el router"

/ip/firewall/filter/add chain=forward connection-state=established,related action=accept
/ip/firewall/filter/add chain=forward connection-state=invalid action=drop
/ip/firewall/filter/add chain=forward in-interface=ether2 out-interface=ether1 action=accept
/ip/firewall/filter/add chain=forward action=drop comment="Resto en forward"

/ip/firewall/nat/add chain=srcnat out-interface=ether1 action=masquerade
```

El orden importa: las reglas se evalúan de arriba abajo, y el `drop` final de cada cadena tiene que quedar el último. `input` protege al propio router; `forward`, lo que lo atraviesa.

## Dos puertas que este cortafuegos no cierra

Estas reglas solo filtran IPv4. Si usas IPv6, necesitas las equivalentes en `/ipv6/firewall/filter`.

Además, el acceso por MAC (MAC-Telnet y MAC-WinBox) funciona por debajo de IP, así que el cortafuegos no lo para. La [guía de seguridad de MikroTik](https://manual.mikrotik.com/docs/getting-started/securing-your-router/) lo desactiva así, junto con el anuncio a los vecinos:

```text
/tool/mac-server/set allowed-interface-list=none
/tool/mac-server/mac-winbox/set allowed-interface-list=none
/ip/neighbor/discovery-settings/set discover-interface-list=none
```

## Antes de tocar nada en remoto

Cuando ya gestiones el router por red, entra en Safe Mode con Ctrl+X antes de cambiar reglas. Si la sesión se corta, RouterOS [deshace los cambios](https://manual.mikrotik.com/docs/getting-started/configuration-management/), aunque puede tardar alrededor de un cuarto de hora en darse cuenta. Cuando compruebes que sigues dentro, pulsa Ctrl+X otra vez para conservarlos. Te lo dice alguien que ha puesto en un MikroTik alguna regla de firewall donde no tocaba.

Guarda también dos copias distintas:

```text
/export file=chr-edge-01-base
/system/backup/save name=chr-edge-01-bin
```

La primera es texto legible, útil para Git y para ver qué ha cambiado. No incluye los usuarios ni sus contraseñas, y omite los secretos. La segunda es binaria y conviene restaurarla en la misma versión de RouterOS. Las dos se quedan dentro del router hasta que las descargas, así que descárgalas.

Antes de saltar de versión, haz además un snapshot de la máquina en el hipervisor. Y si vas a activar FastTrack para ganar velocidad, ten en cuenta que se salta colas simples, IPsec y parte del marcado de paquetes.

Prueba la configuración en un CHR de laboratorio antes de ponerla delante de nada importante.

## Para seguir

- [La página completa de MikroTik CHR](https://docs.frikiteam.es/doc/networking/vrouter_mikrotik_chr/), con la lista de comprobación operativa
- [OPNsense como cortafuegos virtual](vrouter_opnsense.md)
