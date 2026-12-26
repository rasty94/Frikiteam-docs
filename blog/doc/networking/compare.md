---
title: "Que por SSH solo entren los administradores, en Tailscale, NetBird y ZeroTier"
description: "La misma regla escrita en las tres redes mesh. Se ve enseguida cuál te resulta más fácil de mantener."
updated: 2026-12-26
---

Montas la red, das de alta servidores y portátiles y todo se ve con todo. Funciona tan bien que se queda así, hasta que caes en que el portátil de cualquiera puede abrir una sesión contra la base de datos.

La regla que casi todo el mundo quiere primero es sencilla: los administradores entran por SSH a los servidores y nadie más. Escribirla en las tres redes enseña en qué se diferencian mejor que una tabla de características.

## Tailscale: un fichero

Las reglas viven en un documento de texto, la política de la tailnet, que se edita en el panel y puedes guardar en Git. La sintaxis actual son los [*grants*](https://tailscale.com/docs/features/access-control/grants):

```json
{
  "groups": {
    "group:admins": ["ana@example.com"]
  },
  "tagOwners": {
    "tag:server": ["group:admins"]
  },
  "grants": [
    {"src": ["group:admins"], "dst": ["tag:server"], "ip": ["tcp:22"]}
  ],
  "tests": [
    {"src": "ana@example.com", "accept": ["tag:server:22"]},
    {"src": "luis@example.com", "deny": ["tag:server:22"]}
  ]
}
```

Los servidores se identifican con una etiqueta, que se pone al darlos de alta: `sudo tailscale up --advertise-tags=tag:server`. Las máquinas etiquetadas dejan de pertenecer a una persona.

Todo lo que no esté permitido queda denegado, así que al sustituir la política inicial, que lo permite todo, se corta cualquier otra cosa que estuvieras usando. El bloque `tests` es lo que más me gusta: si un cambio futuro abre el acceso a quien no debe, la consola rechaza guardarlo.

## NetBird: grupos y políticas en el panel

Aquí no hay fichero que editar. Creas los grupos `admins` y `servers`, metes en cada uno sus máquinas o usuarios, y añades una [política](https://docs.netbird.io/manage/access-control) con estos valores: origen `admins`, destino `servers`, protocolo TCP, puerto 22, en un solo sentido.

Falta el paso que se olvida. NetBird trae una política `Default` que conecta todo con todo, y tu regla nueva no restringe nada mientras siga ahí. Bórrala cuando hayas comprobado que las tuyas cubren lo que necesitas.

Se entiende de un vistazo y lo maneja alguien que no quiere aprender una sintaxis. A cambio, para revisar quién cambió qué dependes del panel en lugar de un `git diff`.

## ZeroTier: filtrar paquetes

ZeroTier emula una red Ethernet y sus [*flow rules*](https://docs.zerotier.com/rules/) actúan como un cortafuegos sin estado sobre los paquetes. No piensas en quién inicia una conexión, sino en qué paquetes pasan:

```text
drop
  not ethertype ipv4
  and not ethertype arp
  and not ethertype ipv6
;
tag role
  id 1000
  enum 0 none
  enum 1 admin
  default none
;
accept
  ipprotocol tcp
  and dport 22
  and tseq role 1
;
break
  chr tcp_syn
  and not chr tcp_ack
;
accept;
```

La etiqueta `role` se asigna a cada miembro en el panel. La primera regla que acepta deja pasar el puerto 22 si quien envía es administrador. La siguiente corta cualquier otro intento de abrir una conexión TCP, y el `accept` final deja circular lo demás: las respuestas, el ping y **todo el UDP**. Si necesitas cerrar UDP, tienes que escribirlo.

Es la opción que más control da sobre el tráfico y la que más fácil se escribe mal.

## Compruébalo desde el lado que no debe entrar

Da igual la herramienta. Desde una máquina sin permiso, `nc -vz <ip-del-servidor> 22` tiene que fallar; desde la de un administrador, responder. La primera prueba es la que importa y la que casi nunca se hace.

Y antes de cerrar nada, deja una vía de entrada que no dependa de la malla, como una consola del proveedor.

Para repartir SSH entre personas y servidores, yo me quedaría con Tailscale o NetBird: Tailscale si quieres las reglas en texto y con pruebas, NetBird si prefieres el panel o necesitas el servidor en tu casa. Las reglas de ZeroTier las reservaría para cuando ya lo usas porque necesitas capa 2.

Los ejemplos están contrastados con la documentación de cada proyecto, sin probar en una red real.

## Para seguir

- [Quién gobierna la red y con qué licencia](vpn_overlay_comparison.md)
- [La tabla comparativa de las tres](https://docs.frikiteam.es/doc/networking/compare/)
- [Dar de alta servidores en NetBird sin navegador](netbird.md)
