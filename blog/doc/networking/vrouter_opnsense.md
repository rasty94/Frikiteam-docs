---
title: "Instalar OPNsense en una máquina virtual y llegar a su panel a la primera"
description: "Instalar OPNsense sobre Proxmox o KVM: qué interfaz es cada cual, las credenciales por defecto, VirtIO, VLANs, segundo factor y copias."
updated: 2026-12-26
---

Un cortafuegos con `nftables` escrito a mano funciona muy bien hasta que hay diez VLANs, dos VPN y más de una persona tocando reglas. OPNsense, basado en FreeBSD, pone todo eso detrás de una interfaz web y saca dos versiones mayores al año.

Virtualizarlo es cómodo. También es fácil acabar en los primeros diez minutos sin poder entrar, así que vamos en orden.

## La máquina

Para uso normal, [la especificación «razonable» oficial](https://docs.opnsense.org/manual/hardware.html) es de dos núcleos, 4 GB de RAM y 40 GB de SSD. El instalador necesita al menos 3 GB de memoria. Si piensas activar detección de intrusiones, ve a 8 GB.

Ponle dos interfaces `virtio`, una para la WAN y otra para la LAN, e instala sobre ZFS. Así cada actualización puede tener un entorno de arranque al que volver.

## Cuál es la WAN

El instalador asume que la primera interfaz es la LAN y la segunda la WAN, [justo al revés](https://docs.opnsense.org/manual/install.html) de como mucha gente las crea en el hipervisor. Puedes reasignarlas desde la consola. Compara las direcciones MAC con las que muestra Proxmox y no lo des por supuesto.

De fábrica, la interfaz web está en `https://192.168.1.1`, con usuario `root` y contraseña `opnsense`. Cámbiala lo primero.

Hay un choque frecuente en laboratorios caseros: si la WAN cuelga de tu router y tu casa también usa `192.168.1.0/24`, tendrás la misma red a los dos lados. Cambia la de la LAN. Y en ese caso tampoco bloquees las redes privadas en la WAN, porque tu WAN es una de ellas. Con una WAN pública, sí: bloquea redes privadas y bogons.

## El detalle de VirtIO

Con tarjetas virtuales, delegar el cálculo de checksums en la tarjeta suele dar conexiones que se cuelgan o paquetes perdidos sin causa aparente. En Interfaces → Settings, las casillas para desactivar la descarga de checksum, TSO y LRO [vienen marcadas](https://docs.opnsense.org/manual/interfaces_settings.html). Comprueba que siguen así, sobre todo si has importado una configuración, y reinicia si cambias algo.

## Segmentar

Para las VLANs, dale a la interfaz LAN de la máquina un puerto en un bridge VLAN-aware de Proxmox sin etiqueta fija, de modo que lleguen todas. Luego las creas en OPNsense, en Interfaces → Other Types → VLAN.

Empieza con servidores, usuarios e invitados, y escribe reglas por puerto y destino. Una regla `any any` entre segmentos deja las VLANs de adorno. Los alias ayudan a que las reglas se entiendan seis meses después.

La regla *anti-lockout* de la LAN está para que no te cierres la puerta. Déjala mientras no tengas otra vía de acceso probada.

## Segundo factor, con red debajo

El acceso con TOTP tiene [varios pasos](https://docs.opnsense.org/manual/how-tos/two_factor.html) y el orden importa. Añades un servidor TOTP en System → Access → Servers, generas la semilla en tu usuario, y lo pruebas en System → Access → Tester. Solo cuando la prueba funcione, cambias el servidor de autenticación en System → Settings → Administration.

Ojo al entrar: en el campo de contraseña van el código y la contraseña juntos.

Deja abierta la consola del hipervisor mientras haces este cambio. Es tu salida si algo va mal.

## Copias y actualizaciones

Toda la configuración vive en un solo fichero, `config.xml`, que descargas desde System → Configuration → Backups. Guárdalo fuera del propio cortafuegos y trátalo como un secreto, porque lo es.

Antes de una versión mayor, descarga ese fichero y haz un snapshot de la máquina. Después de actualizar, comprueba que la WAN sale, que las VPN levantan y que los complementos siguen ahí.

Si el cortafuegos no puede parar, se montan dos con direcciones virtuales CARP, sincronización de estados por una interfaz dedicada y réplica de la configuración del primero al segundo. Yo no empezaría por ahí. Antes quiero una copia que sepa restaurar y unas reglas que entienda.

Los pasos salen de la documentación oficial, sin recorrerlos en una instalación nueva.

## Para seguir

- [La página completa de OPNsense](https://docs.frikiteam.es/doc/networking/vrouter_opnsense/), con riesgos comunes y lista de comprobación
- [MikroTik CHR](vrouter_mikrotik_chr.md), si lo tuyo es más enrutar que filtrar
