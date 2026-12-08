---
title: "Android enchufado 24/7: los ajustes por ADB de un móvil servidor"
description: "Los ajustes que dejan un OnePlus 7T con LineageOS 24.0 listo para vivir enchufado como servidor, todos por ADB: terminar el primer arranque sin asistente, carga limitada al 80 %, modo avión con Wi-Fi, aplicaciones desactivadas, Homedroid y scrcpy."
keywords: "android servidor 24/7, lineageos charging control, límite de carga 80, adb settings put, modo avión wifi, pm disable-user, device_provisioned, scrcpy, homedroid, doze, oneplus 7t, hotdogb"
tags: ['linux', 'best-practices', 'troubleshooting']
updated: 2026-12-08
difficulty: intermediate
estimated_time: 14 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "Un Android con ADB accesible sin usar la pantalla"
  - "`adb` y `scrcpy` en el ordenador"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Android enchufado 24/7: los ajustes por ADB de un móvil servidor

## El problema

Un móvil está pensado para ir en el bolsillo: se carga hasta el 100 %, busca cobertura, sincroniza cuentas, se actualiza solo y duerme las aplicaciones que no usas. Como servidor doméstico vive enchufado, sin SIM y sin nadie que lo mire, y casi todo eso sobra o estorba. Una batería al 100 % y conectada todo el día, además, se degrada y puede hincharse.

En este caso hay una dificultad añadida: la pantalla está rota, así que ningún ajuste se puede cambiar desde la interfaz. Todo lo de esta página se hace por ADB, con el acceso que dejan abierto [ADB sin pantalla](oneplus7t_adb_sin_pantalla.md) y [Recovery con ADB root](oneplus7t_recovery_adb_root.md).

!!! info "Qué está probado y qué no"
    Los valores son los de las notas del proyecto, tomadas con el OnePlus 7T (LineageOS `24.0-20261204-NIGHTLY`) funcionando.

    Los comandos genéricos de Android (modo avión, Wi-Fi, aplicaciones, animaciones, lista blanca de ahorro de batería) se volvieron a probar el 08/12/2026 en un emulador con Android 15, no en el OnePlus. Los del control de carga son propios de LineageOS: su sintaxis sale del código de LineageOS 24.0, las notas no guardan el comando literal y no se han vuelto a ejecutar.

## 📋 Tabla de Contenidos

- [Terminar el primer arranque](#terminar-el-primer-arranque)
- [Limitar la carga al 80 %](#limitar-la-carga-al-80)
- [Modo avión con Wi-Fi](#modo-avion-con-wi-fi)
- [Lo que se desactiva](#lo-que-se-desactiva)
- [Animaciones a cero](#animaciones-a-cero)
- [Homedroid, sin que Android lo duerma](#homedroid-sin-que-android-lo-duerma)
- [Ver la interfaz con scrcpy](#ver-la-interfaz-con-scrcpy)
- [Comprobar que todo sigue en su sitio](#comprobar-que-todo-sigue-en-su-sitio)
- [Troubleshooting](#troubleshooting)
- [Buenas prácticas](#buenas-practicas)
- [Referencias](#referencias)

## Terminar el primer arranque

Las imágenes modificadas llevan `ro.setupwizard.mode=DISABLED` para que el asistente de bienvenida no aparezca. Tiene un efecto secundario: el asistente es quien marca el móvil como configurado. Sin él, Android se queda con `device_provisioned=0` y `user_setup_complete=0`, y con esos valores no muestra el lanzador ni los botones de navegación.

Se marca a mano, una vez. Queda guardado en `/data`:

```bash
adb shell settings put global device_provisioned 1
adb shell settings put secure user_setup_complete 1
adb shell settings put global development_settings_enabled 1
adb shell settings put global adb_enabled 1
adb shell pm disable-user --user 0 org.lineageos.setupwizard
```

Las dos primeras líneas son el arreglo. La tercera y la cuarta dejan activadas las opciones de desarrollador y la depuración USB también en los ajustes. La última desactiva el asistente, para que no vuelva a intentarlo.

## Limitar la carga al 80 %

LineageOS trae un control de carga que una aplicación sin root no puede ofrecer. Se gobierna con tres ajustes del proveedor propio de LineageOS (`content://lineagesettings/system`), y así quedaron en este móvil:

| Ajuste | Valor | Significado |
|---|---|---|
| `charging_control_enabled` | `1` | Control de carga activado |
| `charging_control_mode` | `3` | Modo de límite fijo |
| `charging_control_charging_limit` | `80` | Porcentaje en el que deja de cargar |

Los modos, según el código de LineageOS: `1` es automático, `2` es manual y `3` es límite.

El comando `settings` de LineageOS acepta la opción `--lineage` para leer y escribir en ese proveedor:

```bash
adb shell settings put --lineage system charging_control_enabled 1
adb shell settings put --lineage system charging_control_mode 3
adb shell settings put --lineage system charging_control_charging_limit 80
```

Y para leerlos:

```bash
adb shell settings get --lineage system charging_control_enabled
adb shell settings get --lineage system charging_control_mode
adb shell settings get --lineage system charging_control_charging_limit
adb shell dumpsys battery
```

!!! warning "Comprueba que el límite se cumple"
    Que los tres ajustes estén escritos no garantiza que el móvil deje de cargar: depende de que el dispositivo soporte el control de carga. La prueba real es dejarlo enchufado y mirar `level` en `dumpsys battery` al cabo de unas horas.

## Modo avión con Wi-Fi

Sin SIM, la radio móvil solo gasta. El móvil queda en modo avión y con el Wi-Fi encendido:

```bash
adb shell cmd connectivity airplane-mode enable
adb shell svc wifi enable
```

El estado se lee en dos ajustes:

```bash
adb shell settings get global airplane_mode_on   # 1
adb shell settings get global wifi_on            # 2
```

El orden importa. Al activar el modo avión el Wi-Fi se apaga y `wifi_on` pasa a `3`; al encenderlo después queda en `2`. Ese `2` no es un error: en el código de Android significa «Wi-Fi encendido con el modo avión activo».

Para añadir una red Wi-Fi sin tocar la pantalla:

```bash
adb shell cmd wifi add-network "NOMBRE_DE_LA_RED" wpa2 "CONTRASEÑA"
adb shell cmd wifi list-networks
```

El tipo de seguridad puede ser `open`, `owe`, `wpa2`, `wpa3` o `wep`. Bluetooth y NFC se dejaron como estaban.

## Lo que se desactiva

Seis paquetes, con `pm disable-user`. No se desinstala nada, así que se puede deshacer.

| Paquete | Qué es | Por qué fuera |
|---|---|---|
| `org.lineageos.updater` | El actualizador de LineageOS | Una actualización volvería a escribir las particiones modificadas y cerraría ADB |
| `com.stevesoltys.seedvault` | La copia de seguridad Seedvault | No hay datos de usuario que copiar |
| `org.lineageos.twelve` | El reproductor de música | No se usa |
| `com.google.android.syncadapters.calendar` | Sincronización de calendario | No hay cuenta |
| `com.google.android.syncadapters.contacts` | Sincronización de contactos | No hay cuenta |
| `com.android.cellbroadcastreceiver.module` | Alertas de difusión móvil | Sin SIM no llegan |

```bash
for p in \
  org.lineageos.updater \
  com.stevesoltys.seedvault \
  org.lineageos.twelve \
  com.google.android.syncadapters.calendar \
  com.google.android.syncadapters.contacts \
  com.android.cellbroadcastreceiver.module
do
  adb shell pm disable-user --user 0 "$p"
done

# Lista de paquetes desactivados
adb shell pm list packages -d
```

Para recuperar uno: `adb shell pm enable <paquete>`.

!!! warning "Sin actualizador, los parches de seguridad son trabajo tuyo"
    Desactivar el actualizador es lo que mantiene el acceso, y también lo que deja el móvil sin actualizaciones automáticas. Actualizar pasa a ser bajar la compilación nueva, volver a modificar las imágenes y grabarlas.

## Animaciones a cero

No ahorra nada apreciable en el servidor. Sirve para que la interfaz responda antes cuando se ve por `scrcpy`:

```bash
adb shell settings put global window_animation_scale 0
adb shell settings put global transition_animation_scale 0
adb shell settings put global animator_duration_scale 0
```

## Homedroid, sin que Android lo duerma

[Homedroid](https://github.com/sudiptacmd/homedroid) es la aplicación que hace de servidor: mantiene en marcha un servidor SSH y un servidor web Caddy sin root. Se instala desde el ordenador, comprobando antes la suma del APK con el fichero que publica el proyecto:

```bash
grep arm64-v8a homedroid-SHA256SUMS | shasum -a 256 -c -
adb install homedroid-1.0.0-arm64-v8a.apk
```

Un servidor no puede depender del ahorro de batería. Hay que comprobar que la aplicación está en la lista blanca de Doze, el mecanismo con el que Android duerme lo que lleva tiempo en segundo plano:

```bash
adb shell dumpsys deviceidle whitelist | grep dev.homedroid
```

En este móvil ya estaba. Si no aparece, se añade:

```bash
adb shell dumpsys deviceidle whitelist +dev.homedroid
```

Lo que hace Homedroid por dentro y qué servicios lleva está en [el recorrido completo](oneplus7t_servidor_domestico.md#homedroid-el-servidor).

## Ver la interfaz con scrcpy

Para lo poco que exige mirar la interfaz, `scrcpy` la muestra en el ordenador. El script del proyecto, con el número de serie cambiado por un marcador:

```bash
#!/usr/bin/env bash
set -euo pipefail

# Lanza scrcpy para el OnePlus 7T (pantalla rota: panel apagado y dispositivo despierto).
# Uso:
#   ./scripts/scrcpy.sh                # usa el serial USB por defecto
#   ./scripts/scrcpy.sh <serial o IP>  # o cualquier serial/IP pasado como argumento

SERIAL="${1:-TU_SERIAL}"

exec scrcpy -s "$SERIAL" --stay-awake --turn-screen-off --no-audio
```

- `--stay-awake` mantiene el móvil despierto mientras `scrcpy` está conectado y el móvil enchufado.
- `--turn-screen-off` apaga el panel del móvil, que de todos modos no se ve.
- `--no-audio` evita reenviar el sonido.

Las tres opciones están comprobadas con `scrcpy` 5.0.1. El número de serie lo da `adb devices`.

## Comprobar que todo sigue en su sitio

Un bloque de solo lectura para repasar el estado después de un reinicio o de una reinstalación:

```bash
adb shell getprop ro.lineage.version
adb shell settings get global device_provisioned
adb shell settings get secure user_setup_complete
adb shell settings get --lineage system charging_control_enabled
adb shell settings get --lineage system charging_control_mode
adb shell settings get --lineage system charging_control_charging_limit
adb shell settings get global airplane_mode_on
adb shell settings get global wifi_on
adb shell pm list packages -d
adb shell dumpsys deviceidle whitelist | grep dev.homedroid
adb shell dumpsys battery
```

Los valores esperados, por orden: la versión de LineageOS, `1`, `1`, `1`, `3`, `80`, `1`, `2`, los seis paquetes de la tabla más `org.lineageos.setupwizard`, la línea de Homedroid y un `level` que no pase de 80.

## Troubleshooting

| Síntoma | Causa | Arreglo |
|---|---|---|
| Arranca, pero sin lanzador ni botones de navegación | `device_provisioned` y `user_setup_complete` valen 0 | Los cinco comandos de [Terminar el primer arranque](#terminar-el-primer-arranque) |
| La batería sube hasta el 100 % | El control de carga no está activado, o no está en modo límite | Leer los tres ajustes; deben valer `1`, `3` y `80` |
| Tras reiniciar no hay Wi-Fi | El Wi-Fi no se encendió después de activar el modo avión | `adb shell svc wifi enable` por USB y comprobar que `wifi_on` vale `2` |
| Los servicios de Homedroid se paran al cabo de unas horas | Android duerme la aplicación | Añadirla a la lista blanca de Doze |
| ADB deja de responder después de una actualización | El actualizador ha vuelto a escribir las particiones originales | Entrar por el recovery modificado y volver a grabar las imágenes |
| Falta una función después de desactivar paquetes | Uno de los paquetes desactivados la daba | `adb shell pm enable <paquete>` |

## Buenas prácticas

- **Empieza por el límite de carga.** Es el único ajuste que protege el hardware.
- **Desactiva, no desinstales.** Con `pm disable-user` cada cambio se deshace con un comando.
- **Guarda los comandos en un script.** Si algún día hay que formatear `/data`, todos estos ajustes se pierden y hay que repetirlos.
- **Repasa el estado después de cada reinicio** con el bloque de solo lectura.
- **Vigila la temperatura** las primeras semanas. En reposo, este móvil ronda los 31 °C de CPU y los 25 °C de batería.

## Referencias

- [Recorrido completo: un OnePlus 7T con la pantalla rota como servidor doméstico](oneplus7t_servidor_domestico.md)
- [ADB sin pantalla: parchear product y system_ext](oneplus7t_adb_sin_pantalla.md)
- [Recovery de LineageOS con ADB root](oneplus7t_recovery_adb_root.md)
- [LineageOS: modos del control de carga (`HealthInterface.java`)](https://github.com/LineageOS/android_lineage-sdk/blob/lineage-24.0/sdk/src/java/lineageos/health/HealthInterface.java)
- [Homedroid](https://github.com/sudiptacmd/homedroid)
- [scrcpy](https://github.com/Genymobile/scrcpy)
