---
title: "VyOS sin quedarte fuera: cambiar un router por SSH con red de seguridad"
description: "Cómo se aplica un cambio en VyOS, por qué commit y save son cosas distintas y cómo tocar el cortafuegos sin perder el acceso."
updated: 2026-12-26
---

Estás conectado por SSH al router, cambias una regla del cortafuegos, pulsas Intro y la terminal se queda congelada. Acabas de cortar la rama en la que estabas sentado.

VyOS tiene una red para eso, y de paso una forma de trabajar que merece la pena: la configuración es un árbol de texto que editas, revisas y solo entonces aplicas. Vamos a montar un router mínimo con ella.

## Dos modos y tres pasos

Al entrar estás en modo operativo, donde puedes mirar pero no cambiar nada. Con `configure` pasas a editar una copia de la configuración:

```bash
configure
set system host-name vyos-lab
compare
commit
save
exit
```

`set` y `delete` solo tocan la copia. `compare` te enseña qué va a cambiar. `commit` lo valida y lo aplica al router en marcha, y `save` lo escribe para el siguiente arranque. Si te saltas `save`, todo funciona perfectamente hasta que la máquina se reinicia.

## Un router que sale a Internet

Con `eth0` hacia fuera y `eth1` hacia tu red:

```bash
configure
set interfaces ethernet eth0 address 'dhcp'
set interfaces ethernet eth1 address '192.168.10.1/24'
set interfaces ethernet eth1 description 'LAN'
set system name-server '1.1.1.1'

set nat source rule 100 outbound-interface name 'eth0'
set nat source rule 100 source address '192.168.10.0/24'
set nat source rule 100 translation address 'masquerade'

set service ssh port '22'
commit
save
```

La línea de SSH hace falta porque en la configuración por defecto el servicio no está activo. Cambia también la contraseña del usuario `vyos`, y en cuanto puedas pasa a clave pública.

Esta sintaxis es la de VyOS 1.4 en adelante. En 1.3 varias cosas se escribían de otra manera, así que mira `show version` antes de pegar nada y usa la documentación de esa versión.

## El cortafuegos, con el paracaídas puesto

Queremos que al router solo se pueda entrar por SSH desde la LAN. Primero asegúrate de que lo que ya funciona está guardado. Luego:

```bash
set firewall global-options state-policy established action 'accept'
set firewall global-options state-policy related action 'accept'
set firewall ipv4 input filter default-action 'drop'
set firewall ipv4 input filter rule 10 action 'accept'
set firewall ipv4 input filter rule 10 inbound-interface name 'eth1'
set firewall ipv4 input filter rule 10 protocol 'tcp'
set firewall ipv4 input filter rule 10 destination port '22'
set firewall ipv4 input filter rule 50 action 'accept'
set firewall ipv4 input filter rule 50 source address 127.0.0.0/8
compare
commit-confirm 5
```

La regla 50 acepta lo que el router se envía a sí mismo. Si también da DHCP o DNS a la LAN, añade una regla para cada uno.

`commit-confirm 5` aplica los cambios y te da cinco minutos. Abre una segunda sesión SSH desde la LAN. Si entra, vuelve a la primera y escribe `confirm`, y después `save`.

Si no entra, no hagas nada. Pasados los cinco minutos, el router [se reinicia y arranca con la configuración guardada](https://docs.vyos.io/en/latest/cli.html). Es un reinicio de verdad, con su corte para todos los que pasan por él, así que no lo pruebes a mediodía en una red con gente. Algunas versiones permiten cambiarlo para que recargue sin reiniciar. Y por eso no se hace `save` antes de `confirm`: guardarías el error.

Ojo con el `default-action 'drop'`: también bloquea al router todo lo demás que venga de tu LAN. Si el router reparte DHCP, resuelve DNS o quieres que responda al ping, cada cosa necesita su regla. Las dos primeras líneas del bloque dejan pasar las respuestas a lo que el propio router inicia, como sus consultas DNS.

Estas reglas protegen al router. El tráfico que lo atraviesa va por la cadena `forward`, que aquí no hemos tocado.

## Que quede escrito fuera

Lo mejor de que la configuración sea texto llega ahora:

```bash
show configuration commands
```

Eso te devuelve el router entero como una lista de órdenes `set`. Guárdala en un repositorio privado (lleva datos de tu red y puede llevar secretos) y tendrás historial, diferencias legibles y una receta para rehacerlo en una máquina limpia. El siguiente paso, cuando te apetezca, es aplicar los cambios desde ahí con la colección de Ansible `vyos.vyos`.

Decide una cosa desde el principio: si el repositorio manda, lo que alguien cambie a mano se pierde o se trae al repositorio. Dos fuentes de verdad son ninguna.

## Para seguir

Si vas a hablar BGP con alguien, lee antes [ASN y BGP](asn_bgp.md). OSPF, BGP, despliegue en Proxmox y una tabla de averías están en la [página de VyOS de la documentación](https://docs.frikiteam.es/doc/networking/vrouter_vyos/).
