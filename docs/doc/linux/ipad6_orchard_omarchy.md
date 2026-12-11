---
title: "Orchard y Omarchy A en un iPad 6: instalar y arrancar Linux con checkm8"
description: "Los comandos para instalar Omarchy A en un iPad 6 Wi-Fi con Orchard desde un Mac, arrancarlo en cada encendido, entrar por SSH o consola serie y actualizarlo, con lo que falla y lo que no se ha probado."
keywords: "orchard, omarchy a, ipad 6, ipad7,5, j71b, checkm8, pongoos, m1n1, orchard install, orchard launch, dfu, dual-boot ipados, apfs"
tags: ['linux', 'troubleshooting']
updated: 2026-12-11
difficulty: advanced
estimated_time: 10 min
category: Linux
status: published
last_reviewed: 2026-12-11
prerequisites:
  - "Un iPad compatible, con iPadOS encendido, desbloqueado y de confianza"
  - "Un Mac o un Linux con `curl` y un cable USB de datos"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Orchard y Omarchy A en un iPad 6: instalar y arrancar Linux con checkm8

## El problema

Quieres Linux en un iPad sin perder iPadOS y no hay una ISO que arrancar: Apple no acepta una imagen sin firmar, el espacio hay que sacarlo de APFS y cada arranque en frío pasa por un ordenador. Esta página recoge los comandos con los que lo hice en un iPad 6 Wi-Fi, para que el recorrido, contado en [Linux en un iPad 6](linux_en_un_ipad_6.md), se pueda repetir.

!!! info "Qué está probado y qué no"
    - **Probado en mi equipo:** iPad 6 Wi-Fi (`iPad7,5`, placa `j71b`) con iPadOS 17.7.11, desde un MacBook Pro con M3 Pro, con Orchard 0.4.13 y Omarchy A 0.5.0 (`stable`). La instalación terminó y `orchard devices` mostró el sistema instalado. Arranqué y entré por SSH y por consola serie con uso básico; el DFU, la IP y los comandos de acceso son los de mis notas.
    - **Copiado de la documentación de Orchard, no repetido:** la instalación de Orchard con `curl`, las opciones de `orchard install` y `orchard launch` que explico y el modo DFU en otros modelos.
    - **No medido:** rendimiento, batería, táctil y cualquier uso más allá de arrancar e iniciar sesión.

!!! warning "Es una instalación en el almacenamiento interno"
    Orchard parte iPadOS para dejar sitio y borra lo que haya detrás de él antes de instalar. Haz copia del iPad antes. Y no publiques el ECID, el UDID ni el número de serie del dispositivo.

## 📋 Tabla de Contenidos

- [Cómo arranca](#como-arranca)
- [Requisitos](#requisitos)
- [Instalar Orchard](#instalar-orchard)
- [Hacer sitio y instalar](#hacer-sitio-e-instalar)
- [Arrancar Linux cada vez](#arrancar-linux-cada-vez)
- [Entrar en el iPad](#entrar-en-el-ipad)
- [Actualizar](#actualizar)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Cómo arranca

```text
Mac ── checkm8 ── PongoOS ── m1n1 ── kernel de Linux (en la RAM del iPad)
```

El A10 Fusion tiene el fallo de ROM checkm8. Con él, el Mac mete PongoOS por USB y este carga m1n1, que arranca el kernel de Linux desde la partición de arranque que el instalador deja junto a iPadOS. Es un arranque *tethered*: cada encendido en frío pasa por `orchard launch`. Según la documentación del proyecto, el instalador escribe dos particiones al lado de iPadOS, una de arranque en FAT32 y la raíz de Omarchy A en ext4, y no toca APFS ni ninguna partición que su plan no nombre.

## Requisitos

- **iPad:** un iPad 6 Wi-Fi necesita iPadOS 16 o posterior según la web del proyecto. El mío estaba en 17.7.11.
- **Ordenador:** macOS o Linux. En macOS, `Orchard.app` en `~/Applications` y `orchard` en `~/.local/bin`.
- **Cable USB de datos.** Yo usé uno USB-A a Lightning. Desde el MacBook probé un hub USB-C y un adaptador simple: con el hub tuve incompatibilidades y el adaptador simple fue lo que mejor funcionó.
- **Espacio:** el instalador pide como mínimo 10 GB libres detrás de iPadOS (más una partición de arranque de 512 MiB). Con iPadOS 17.7.10 y unos 22 GB ocupados, APFS no los cedía; tras restaurar de fábrica a 17.7.11 pude reservar 16 GB.

## Instalar Orchard

Es el comando de la documentación de Orchard. Léelo antes de ejecutarlo, porque es un `curl | sh`:

```bash
curl -fsSL https://github.com/OrchardLinux/tools/releases/latest/download/install.sh | sh
```

Con el iPad conectado, desbloqueado y de confianza:

```bash
orchard doctor          # qué tiene y qué le falta este ordenador
orchard devices         # lista los dispositivos y su modo
```

## Hacer sitio e instalar

La instalación hace dos cosas: reduce el contenedor de iPadOS (el reparto) y luego escribe Omarchy A. Yo empecé desde la ventana de `Orchard.app`, pero se quedó bloqueada y acabé por terminal con este comando, que es el de mis notas:

```bash
orchard install omarchy-a --channel stable --no-split --yes --ssh --ios 17.7.11
```

- `--channel stable` elige la última versión estable (`edge` es la de desarrollo).
- `--no-split` instala en el reparto que ya existe; con `--split GB` el instalador reduciría iPadOS primero.
- `--yes` contesta las preguntas de confirmación.
- `--ssh` deja entrar desde este ordenador por SSH con sus claves.
- `--ios 17.7.11`: el valor lo propone la propia aplicación de Orchard; no lo he encontrado explicado en las páginas de la documentación que leí.

La instalación pide una contraseña del usuario (8 caracteres o más) y un PIN de 6 dígitos de la pantalla de bloqueo. A mí me llevó 2 min 29 s y terminó con `Omarchy A is ready`. El estado se ve con:

```bash
orchard devices         # Mode: linux · System: installed · Product: Omarchy
```

## Arrancar Linux cada vez

Al encender el iPad sin el ordenador arranca iPadOS. Para Linux:

1. Conecta el iPad al Mac, con iPadOS encendido.
2. Entra en modo DFU. En el iPad 6, según mis notas: mantén **Encendido + Home** hasta que se apague la pantalla y 3 s más, suelta **Encendido** y sigue con **Home** unos 10 s hasta ver la pantalla negra. En otro modelo cambia la combinación.
3. Lanza el sistema:

```bash
orchard launch
```

Con más de un sistema instalado lista los de arranque y pide uno; `--list` los muestra sin arrancar ninguno.

## Entrar en el iPad

Con el cable conectado, por SSH (la IP es la que fija la red USB) o por consola serie:

```bash
ssh tablet@172.16.42.1
screen /dev/cu.usbmodem* 115200
```

`tablet` es el usuario que creé; el tuyo es el que pongas en la instalación.

## Actualizar

Desde el escritorio, **Update > Omarchy**, y para el canal **Update > Channel**. Por terminal, dentro del iPad:

```bash
omarchy-channel-set stable   # solo versiones estables
omarchy-channel-set edge     # desarrollo continuo
passwd                       # cambia la contraseña de la instalación
```

## Troubleshooting

| Síntoma | Causa probable | Qué hice |
|---|---|---|
| APFS no cede el mínimo de 10 GB | iPadOS 17.7.10 con unos 22 GB ocupados | Restaurar de fábrica a iPadOS 17.7.11 y repetir |
| Instalando desde `recovery`, el reinicio USB vuelve a `recovery` | Al intentar dejar solo Linux, con un hub USB-C. Lo achaco a incompatibilidades con el hub y a fallos del proceso | Restaurar iPadOS, usar un adaptador simple y empezar desde iPadOS encendido |
| La app se queda en `Still downloading Omarchy A: 0%` y **Install** no responde | Se canceló la descarga al cambiar de `Edge` a `Stable` | Cerrar la app sin reiniciar el iPad y usar `orchard install` por terminal |
| Una instalación se interrumpe | Corte a mitad | Según la documentación, repetir `orchard install`: inspecciona el disco y ofrece reutilizar lo que dejó a medias |

## Buenas prácticas

- Cambia la contraseña y el PIN de la instalación en cuanto entres.
- No pegues en un foro el ECID, el UDID ni el número de serie.
- Haz copia del iPad antes de repartir el espacio. Es una prueba de concepto: si el iPad es importante para ti, no lo hagas.
- Si hay problemas con el USB, prueba otro cable y un adaptador simple antes que un hub.
- Prevé cerca de una hora para el reparto del espacio.
- Que el sistema sea *tethered* significa que no vale para algo que deba volver solo tras un corte de luz.

## Referencias

- [Linux en un iPad 6: Omarchy A en dual-boot con iPadOS](linux_en_un_ipad_6.md)
- [Orchard Linux](https://orchardlinux.org/)
- [OrchardLinux/tools: README](https://github.com/OrchardLinux/tools)
- [Orchard: `install`](https://github.com/OrchardLinux/tools/blob/main/docs/install.md)
- [Orchard: `launch`](https://github.com/OrchardLinux/tools/blob/main/docs/launch.md)
- [Cómo funciona Omarchy A](https://github.com/OrchardLinux/omarchy-a/blob/main/docs/how-it-works.md)
