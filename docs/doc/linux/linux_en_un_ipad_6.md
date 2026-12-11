---
title: "Linux en un iPad 6: Omarchy A en dual-boot con iPadOS"
description: "Cómo instalé Linux (Omarchy A, sobre Arch Linux ARM) en un iPad de 6.ª generación sin perder iPadOS: lo que hizo falta, lo que falló por el camino y lo que cuesta arrancarlo."
keywords: "linux en ipad, ipad 6, ipad7,5, omarchy a, orchard, checkm8, dual-boot ipados, arch linux arm, pongoos, m1n1, a10 fusion"
tags: ['linux', 'troubleshooting']
updated: 2026-12-11
difficulty: advanced
estimated_time: 5 min
category: Linux
status: published
last_reviewed: 2026-12-11
prerequisites:
  - "Un iPad compatible con checkm8 (A5 a A11) y un cable USB de datos"
  - "Un Mac o un Linux con la terminal a mano"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Linux en un iPad 6: Omarchy A en dual-boot con iPadOS

## El problema

Instalé Linux en mi iPad de 6.ª generación y convive con iPadOS en el mismo almacenamiento de 32 GB. Funciona, pero no se parece a instalar Linux en un portátil: Apple no deja arrancar una imagen sin firmar, el espacio hay que sacarlo de un sistema de ficheros que no se redimensiona como un disco normal y cada arranque necesita un ordenador conectado.

Esto es el recorrido: qué hay detrás, lo que me falló y lo que cuesta tenerlo así. Los comandos, paso a paso, están en [la guía técnica](ipad6_orchard_omarchy.md).

!!! warning "Un solo iPad y un solo ordenador"
    Todo lo que cuento está hecho en un iPad 6 Wi-Fi (`iPad7,5`) desde un Mac, con Omarchy A 0.5.0 (canal `stable`) y Orchard 0.4.13. La web del proyecto marcaba otra versión como última cuando lo miré. No es una receta general: es lo que pasó en mi equipo.

## 📋 Tabla de Contenidos

- [Cómo queda al final](#como-queda-al-final)
- [Qué hay detrás](#que-hay-detras)
- [El espacio](#el-espacio)
- [Lo que falló por el camino](#lo-que-fallo-por-el-camino)
- [Usarlo a diario](#usarlo-a-diario)
- [Lo que se paga](#lo-que-se-paga)
- [Referencias](#referencias)

## Cómo queda al final

El iPad sigue encendiéndose en iPadOS 17.7.11. Junto a él hay una partición Linux de 16 GB con Omarchy A, un escritorio sobre Arch Linux ARM. Para arrancar Linux conecto el iPad al Mac, lo pongo en modo DFU y lanzo `orchard launch`. Una vez dentro, entro por SSH o por la consola serie del cable.

## Qué hay detrás

Un iPad no tiene el arranque de un PC: no hay un menú para elegir un USB. El A10 Fusion del iPad 6 tiene un fallo en su ROM de arranque, **checkm8**, y Orchard lo usa para entrar. La cadena es checkm8, luego PongoOS, luego m1n1 y por último el kernel de Linux. Eso se hace desde el ordenador en cada arranque y vive en la RAM del iPad, así que apagarlo devuelve iPadOS.

![El iPad 6 mostrando por pantalla el registro del kernel de Linux al arrancar en modo hardware-check de Orchard](ipad6-arranque-linux.jpg){width=50%}

*El kernel de Linux arrancando en el iPad, con el registro a pantalla completa (modo `hardware-check` de Orchard). Tapé las direcciones MAC y la clave SSH del registro.*

Orchard es el instalador y el lanzador; Omarchy A es el sistema que se instala. El proyecto lo documenta en [Orchard](https://orchardlinux.org/) y en la explicación de [cómo funciona Omarchy A](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md).

## El espacio

Antes de instalar hay que hacer sitio. iPadOS ocupa un contenedor APFS y el instalador necesita al menos 10 GB libres detrás para Linux. Con iPadOS 17.7.10 yo tenía unos 22 GB usados y APFS no podía cederlos. Restauré el iPad de fábrica a iPadOS 17.7.11 y entonces sí: reservé 16 GB para Linux sin renunciar a iPadOS.

![El iPad 6 con la pantalla del instalador de Orchard: Splitting the storage, con el aviso de que puede tardar unos 30 minutos](ipad6-dividiendo-almacenamiento.jpg){width=50%}

*El iPad durante el reparto del almacenamiento. La pantalla avisa de que puede tardar unos 30 minutos, de que puede quedarse colgado o parecer inactivo y de que no hay que reiniciarlo ni desconectar el cable.*

![La ventana de Orchard en el Mac con el reparto en curso: iPadOS reduciéndose a 16 GB](ipad6-orchard-mac.jpg){width=70%}

*La ventana de Orchard en el Mac en el mismo momento: «iPadOS is shrinking to 16 GB», con 0 de 16 GB liberados.*

## Lo que falló por el camino

| Qué pasó | Qué hice |
|---|---|
| Con iPadOS 17.7.10, APFS no cedía el mínimo de 10 GB | Restaurar de fábrica a iPadOS 17.7.11 y repetir |
| Probé a borrar iPadOS entero y no pude instalar desde modo `recovery`: el reinicio por USB volvía a caer en `recovery` | Lo dejé y volví a restaurar iPadOS |
| En la app gráfica, al cambiar el canal de `Edge` a `Stable`, se canceló la descarga y **Install** quedó bloqueado en `Still downloading Omarchy A: 0%`, con el iPad ya en modo de instalación | Cerrar la app sin reiniciar el iPad y lanzar la instalación por terminal |

Esa última fue la que resolvió todo: por terminal el instalador enganchó el iPad a la primera y acabó en 2 min 29 s.

## Usarlo a diario

El flujo del día a día es el mismo siempre. Arrancar Linux es conectar el cable, entrar en DFU y ejecutar `orchard launch`. Para actualizar, el escritorio tiene un menú **Update** y por terminal se cambia de canal con `omarchy-channel-set`. Lo primero que hay que hacer es cambiar la contraseña temporal con `passwd`.

## Lo que se paga

- **Cada arranque necesita un ordenador.** El arranque es *tethered*: sin Mac y sin cable, el iPad arranca iPadOS. Para algo que quiera tener siempre encendido, es un límite serio.
- **16 GB menos para iPadOS** en un iPad de 32 GB.
- **No he medido nada.** No cuento rendimiento, batería ni qué tal va el escritorio con el táctil: no lo he probado de forma ordenada.

## Referencias

- [Guía técnica: Orchard y Omarchy A en un iPad 6](ipad6_orchard_omarchy.md)
- [Orchard Linux](https://orchardlinux.org/)
- [OrchardLinux/tools en GitHub](https://github.com/OrchardLinux/tools)
- [Cómo funciona Omarchy A](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md)
