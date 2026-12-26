---
title: "pfSense en una máquina virtual: que filtre bien desde el primer día"
description: "Cuánta máquina pide pfSense, qué tarjetas de red darle, el ajuste que hace falta en Proxmox y cómo ordenar las reglas."
updated: 2026-12-26
---

Quieres separar en tu hipervisor lo que da a Internet de lo que no, o sacar la base de datos de la misma red que los portátiles. No te apetece comprar un cortafuegos ni escribir reglas a mano en una consola. Ahí encaja pfSense: un cortafuegos y router que se administra desde el navegador, con años de recorrido a la espalda.

Si tu intención es tener toda la configuración como código, mira antes [VyOS](vrouter_vyos.md). pfSense está pensado para quien va a trabajar en la interfaz web.

## Qué máquina darle

Los [requisitos mínimos de Netgate](https://docs.netgate.com/pfsense/en/latest/hardware/minimum-requirements.html) son modestos: un procesador x86 de 64 bits, 1 GB de RAM y 8 GB de disco. Para algo que vaya a dar servicio, yo partiría de 2 vCPU, 4 GB y 16 GB de disco, y ajustaría mirando el consumo.

De red necesita dos tarjetas como poco: una para la WAN, hacia fuera, y otra para la LAN. Una tercera para una DMZ tiene sentido en cuanto publiques algún servicio, porque así un servidor comprometido no queda al lado de tus equipos.

La descarga se hace con el [Netgate Installer](https://docs.netgate.com/pfsense/en/latest/install/download-installer-image.html), que pide una cuenta en la tienda de Netgate aunque vayas a usar la edición Community. Durante la instalación necesita salir a Internet, así que ten la WAN conectada.

## El ajuste que se olvida en Proxmox

Con tarjetas VirtIO hay que desactivar la suma de comprobación por hardware. Está en System > Advanced, pestaña Networking, opción «Disable hardware checksum offload», y después se reinicia. Lo indica la [guía de Netgate para Proxmox](https://docs.netgate.com/pfsense/en/latest/recipes/virtualize-proxmox-ve.html), que además recorre la creación de la máquina y de los puentes de red.

## Los primeros cinco minutos

Cambia la contraseña de `admin` en el [asistente inicial](https://docs.netgate.com/pfsense/en/latest/config/setup-wizard.html). La de fábrica es pública.

En ese mismo asistente hay una casilla que bloquea las redes privadas en la WAN. Con la WAN conectada a Internet, déjala. En un laboratorio donde la WAN cuelga de tu red de casa, con direcciones tipo 192.168.x.x, esa regla te cortará el tráfico que intentas probar.

No publiques la interfaz de administración en Internet. Entra desde la LAN o por VPN.

## Ordenar las reglas

pfSense [descarta todo lo que no permite una regla](https://docs.netgate.com/pfsense/en/latest/firewall/rule-methodology.html), así que en la WAN el punto de partida ya es cerrado. Añade solo las redirecciones de puertos que de verdad necesites.

Donde la cosa se tuerce con el tiempo es en la LAN y la DMZ. Dos costumbres ayudan mucho. La primera es usar alias: en vez de escribir direcciones sueltas en cada regla, creas un alias como `servidores_web` y cambias la lista en un solo sitio. La segunda es escribir en la descripción de cada regla para qué es y quién la pidió.

Las reglas «temporales» para salir del paso son las que dentro de un año nadie se atreve a borrar. Si pones una, apunta la fecha en la descripción.

En la DMZ piensa al revés que en la LAN. Lo normal es que pueda salir a por actualizaciones y muy poco más, y desde luego no iniciar conexiones hacia tus equipos.

## Antes de fiarte

Descarga una copia de la configuración desde Diagnostics > Backup & Restore y restáurala en una máquina de pruebas. Una copia que nunca has restaurado es una suposición. Y decide qué haréis si la máquina virtual no arranca, porque con ella se cae toda la red que cuelga de ella.

## Para seguir

La ficha de referencia, con la lista de comprobación operativa, está en la [página de pfSense de la documentación](https://docs.frikiteam.es/doc/networking/vrouter_pfsense/). Si dudas entre pfSense y [OPNsense](vrouter_opnsense.md), o quieres saber cuánto rinde el tuyo, tienes la [plantilla de pruebas de rendimiento](vrouter_benchmark_template.md).
