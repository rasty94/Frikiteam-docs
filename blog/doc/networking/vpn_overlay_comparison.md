---
title: "Tailscale, NetBird o ZeroTier: elige por quién quieres que mande en tu red"
description: "Los tres conectan máquinas detrás de NAT sin abrir puertos. La diferencia que pesa es quién gobierna la red y con qué licencia."
updated: 2026-12-26
---

Tienes un NAS en casa, un VPS en un proveedor y un portátil que cambia de wifi cada día. Quieres que se vean entre sí sin abrir puertos en el router ni mantener a mano una configuración de WireGuard por cada par de máquinas.

Tailscale, NetBird y ZeroTier resuelven eso. Instalas un agente, la máquina se apunta a tu red y recibe una dirección estable. El agente intenta una conexión directa entre los dos extremos y, si el NAT no la deja, reenvía el tráfico por un relé. Para empezar, los tres valen. La decisión de verdad es otra: quién tiene el mando de la red.

## El plano de control

Cada red tiene un servidor central que sabe qué máquinas pertenecen a ella, reparte claves y direcciones y decide quién puede hablar con quién. El tráfico va cifrado de extremo a extremo y normalmente no pasa por ahí, pero quien controla ese servidor controla quién entra.

Con Tailscale ese servidor es suyo, en la nube. Es la opción con menos trabajo: inicias sesión con tu proveedor de identidad y ya está. El [plan Personal es gratuito hasta 6 usuarios](https://tailscale.com/pricing). Si no quieres depender de su servicio existe [Headscale](https://github.com/juanfont/headscale), una implementación abierta que no es oficial y que está pensada para una sola red, para uso personal u organizaciones pequeñas.

NetBird también tiene nube propia, pero autohospedarlo es un camino de primera clase. El cliente es BSD-3 y los componentes de servidor son [AGPLv3](https://github.com/netbirdio/netbird/blob/main/LICENSE). Necesitas una máquina con un dominio público, TCP 443 y UDP 3478 abiertos, y Docker Compose.

ZeroTier es distinto por debajo: en vez de una red IP sobre WireGuard, emula un switch Ethernet con su propio protocolo. Eso te sirve si algo necesita estar en la misma capa 2. En autohospedaje hay una trampa que conviene saber antes: desde la versión 1.16, el controlador tiene una [licencia de código disponible](https://github.com/zerotier/ZeroTierOne/blob/dev/nonfree/LICENSE.md) que permite el uso personal y educativo, pero exige licencia de pago para empresas, administraciones y organizaciones sin ánimo de lucro.

## Qué elegiría

Para unos equipos propios, una familia o un grupo pequeño sin ganas de mantener nada, Tailscale. Si la condición es que el plano de control sea tuyo, sobre todo en una empresa, NetBird. ZeroTier lo dejaría para cuando necesitas Ethernet de verdad, por ejemplo un protocolo antiguo que se anuncia por broadcast, y la licencia te encaja.

Lo que no usaría para decidir son las tablas de velocidad que circulan. El rendimiento depende de tu CPU, de tu enlace y sobre todo de si la conexión sale directa o por relé, así que la única cifra útil es la que midas entre tus dos máquinas.

## Probar en diez minutos

Con Tailscale, en cada máquina Linux:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
tailscale ping nombre-de-la-otra-maquina
```

El último comando te dice si la conexión es directa o va por un relé. Si va por relé y te importa la velocidad, `tailscale netcheck` muestra qué está permitiendo tu red.

Con NetBird cambia poco:

```bash
curl -fsSL https://pkgs.netbird.io/install.sh | sh
sudo netbird up
netbird status --detail
```

En un servidor sin navegador, usa una clave de registro con `--setup-key`. Si es autohospedado, indica además tu servidor con `--management-url`. El despliegue del servidor está en el [quickstart de NetBird](https://docs.netbird.io/selfhosted/selfhosted-quickstart).

## Antes de meter servidores

Cambia la política por defecto. Una red recién creada de Tailscale [permite que todos los dispositivos hablen entre sí](https://tailscale.com/docs/features/access-control/acls), y NetBird crea una [política `Default` que hace lo mismo](https://docs.netbird.io/manage/access-control). Es cómodo para la primera prueba y mala idea en cuanto en la misma red conviven el portátil de alguien y la base de datos.

Define grupos (o etiquetas) para servidores y personas, escribe qué puede llegar a qué y en qué puertos, y después borra la regla que lo permite todo. Comprueba desde una máquina que no debería tener acceso que, en efecto, no lo tiene.

## Para seguir

La comparación técnica, con arquitectura y comandos de diagnóstico, está en la [página completa de la documentación](https://docs.frikiteam.es/doc/networking/vpn_overlay_comparison/). Si te decides por ZeroTier, tienes la [instalación y configuración básica](zerotier.md).

Los comandos salen de la documentación de cada proyecto.
