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

Tengo un iPad de 6.ª generación que Apple ya no actualiza y que, como tantos otros, estaba parado por casa. Quería darle una segunda vida, y además me gusta trastear y probar cosas nuevas. Lo que hice fue instalarle Linux sin quitarle iPadOS: conviven en los mismos 32 GB de almacenamiento.

Funciona, pero no se parece a instalar Linux en un portátil: Apple no deja arrancar una imagen sin firmar, el espacio hay que sacarlo de un sistema de ficheros que no se redimensiona como un disco normal y cada arranque necesita un ordenador conectado.

Esto es el recorrido: qué hay detrás, lo que me falló y lo que cuesta tenerlo así. Los comandos, paso a paso, están en [la guía técnica](ipad6_orchard_omarchy.md).

!!! warning "Una prueba de concepto, en un solo iPad"
    Todo lo que cuento está hecho en un iPad 6 Wi-Fi (`iPad7,5`) desde un MacBook Pro con M3 Pro, con Omarchy A 0.5.0 (canal `stable`) y Orchard 0.4.13. La web del proyecto marcaba otra versión como última cuando lo miré. Esto es una prueba de concepto, no una receta: no me hago responsable de lo que le pase a tu iPad, y si es un dispositivo importante para ti y lo usas, yo no lo haría.

## 📋 Tabla de Contenidos

- [Cómo queda al final](#como-queda-al-final)
- [Qué hay detrás](#que-hay-detras)
- [El espacio](#el-espacio)
- [Lo que falló por el camino](#lo-que-fallo-por-el-camino)
- [Usarlo a diario](#usarlo-a-diario)
- [Lo que se paga](#lo-que-se-paga)
- [Volver atrás](#volver-atras)
- [Para quién tiene sentido](#para-quien-tiene-sentido)
- [Referencias](#referencias)

## Cómo queda al final

El iPad sigue encendiéndose en iPadOS 17.7.11. Junto a él hay una partición Linux de 16 GB con Omarchy A, un escritorio sobre Arch Linux ARM. Para arrancar Linux conecto el iPad al Mac, lo pongo en modo DFU y lanzo `orchard launch`. Una vez dentro, entro por SSH o por la consola serie del cable.

## Qué hay detrás

Un iPad no tiene el arranque de un PC: no hay un menú para elegir un USB. El A10 Fusion del iPad 6 tiene un fallo en su ROM de arranque, **checkm8**, y Orchard lo usa para entrar. La cadena es checkm8, luego PongoOS, luego m1n1 y por último el kernel de Linux. Eso se hace desde el ordenador en cada arranque y vive en la RAM del iPad, así que apagarlo devuelve iPadOS.

![El iPad 6 mostrando por pantalla el registro del kernel de Linux al arrancar en modo hardware-check de Orchard](ipad6-arranque-linux.jpg){width=50%}

*El kernel de Linux arrancando en el iPad durante las pruebas para dejar solo Linux, con el registro a pantalla completa (modo `hardware-check` de Orchard). Tapé las direcciones MAC, la dirección Bluetooth y la clave SSH del registro.*

Orchard es el instalador y el lanzador; Omarchy A es el sistema que se instala. El proyecto lo documenta en [Orchard](https://orchardlinux.org/) y en la explicación de [cómo funciona Omarchy A](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md).

## El espacio

Antes de instalar hay que hacer sitio. iPadOS ocupa un contenedor APFS y el instalador necesita al menos 10 GB libres detrás para Linux. Con iPadOS 17.7.10 yo tenía unos 22 GB usados y APFS no podía cederlos. Restauré el iPad de fábrica a iPadOS 17.7.11 y entonces sí: reservé 16 GB para Linux sin renunciar a iPadOS.

![El iPad 6 con la pantalla del instalador de Orchard: Splitting the storage, con el aviso de que puede tardar unos 30 minutos](ipad6-dividiendo-almacenamiento.jpg){width=50%}

*El iPad durante el reparto del almacenamiento. La pantalla avisa de que puede tardar unos 30 minutos (a mí me llevó cerca de una hora), de que puede quedarse colgado o parecer inactivo y de que no hay que reiniciarlo ni desconectar el cable.*

![La ventana de Orchard en el Mac con el reparto en curso: iPadOS reduciéndose a 16 GB](ipad6-orchard-mac.jpg){width=70%}

*La ventana de Orchard en el Mac en el mismo momento: «iPadOS is shrinking to 16 GB», con 0 de 16 GB liberados.*

## Lo que falló por el camino

| Qué pasó | Qué hice |
|---|---|
| Con iPadOS 17.7.10, APFS no cedía el mínimo de 10 GB | Restaurar de fábrica a iPadOS 17.7.11 y repetir |
| Quise dejar solo Linux, sin iPadOS, y no pude instalar desde modo `recovery`: el reinicio por USB volvía a caer en `recovery`. Lo achaco a incompatibilidades con el hub USB y a fallos del proceso | Lo dejé y volví a restaurar iPadOS |
| Con un hub USB-C me dio problemas | Un adaptador simple de USB-C fue lo que mejor funcionó al final |
| En la app gráfica, al cambiar el canal de `Edge` a `Stable`, se canceló la descarga y **Install** quedó bloqueado en `Still downloading Omarchy A: 0%`, con el iPad ya en modo de instalación | Cerrar la app sin reiniciar el iPad y lanzar la instalación por terminal |

Esa última fue la que resolvió todo: por terminal el instalador enganchó el iPad a la primera y acabó en 2 min 29 s. El reparto de espacio, en cambio, se llevó casi toda la hora.

## Usarlo a diario

De momento lo uso de forma básica y he entrado por distintos medios: por SSH y por la consola serie del cable. Lo mejor fue verlo operativo y sentirlo libre de las ataduras de Apple.

Arrancar Linux es conectar el cable, entrar en DFU y ejecutar `orchard launch`. Para actualizar, el escritorio tiene un menú **Update** y por terminal se cambia de canal con `omarchy-channel-set`. Lo primero que hay que hacer es cambiar la contraseña temporal con `passwd`.

## Lo que se paga

- **Cada arranque necesita un ordenador.** El arranque es *tethered*: sin Mac y sin cable, el iPad arranca iPadOS. Para algo que quieras tener siempre encendido, es un límite serio.
- **16 GB menos para iPadOS** en un iPad de 32 GB.
- **Mucha paciencia con el USB.** El cable, el hub y el adaptador importaron más de lo que esperaba.
- **No he medido nada.** No cuento rendimiento ni batería: mi uso ha sido básico y no lo he probado de forma ordenada.

## Volver atrás

Se puede volver a iPadOS: restaurando el iPad completo desde modo DFU, que borra todo, Linux incluido. Restauré el iPad durante las pruebas, antes de la instalación final. No he probado a quitar Linux de una instalación ya terminada.

## Para quién tiene sentido

Para quien tenga un iPad parado por casa y le guste trastear. Lo recomiendo con ese perfil: darle una segunda vida a un iPad que de otro modo no se usa. Si es tu único iPad, o lo usas a diario, no lo haría: el riesgo de dejarlo sin iPadOS o de tener que restaurarlo es real.

## Referencias

- [Guía técnica: Orchard y Omarchy A en un iPad 6](ipad6_orchard_omarchy.md)
- [Orchard Linux](https://orchardlinux.org/)
- [OrchardLinux/tools en GitHub](https://github.com/OrchardLinux/tools)
- [Cómo funciona Omarchy A](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md)
