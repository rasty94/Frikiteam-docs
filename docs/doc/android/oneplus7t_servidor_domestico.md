---
title: "Un OnePlus 7T con la pantalla rota como servidor doméstico"
description: "El recorrido completo para convertir un OnePlus 7T con la pantalla rota en servidor doméstico: scrcpy, desbloqueo del bootloader a ciegas, LineageOS 24.0, ADB sin pantalla y Homedroid con SSH, Caddy y MCP."
keywords: "oneplus 7t, hotdogb, lineageos 24.0, pantalla rota, scrcpy, adb, fastboot, bootloader, homedroid, servidor doméstico, android sin pantalla, homelab"
tags: ['linux', 'troubleshooting', 'migration']
updated: 2026-12-08
difficulty: advanced
estimated_time: 14 min
category: Linux
status: published
last_reviewed: 2026-12-08
prerequisites:
  - "Manejo de la terminal, de `adb` y de `fastboot`"
  - "Un móvil Android con bootloader desbloqueable y un cable USB de datos"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Un OnePlus 7T con la pantalla rota como servidor doméstico

## El problema

Hace años se me rompió la pantalla del OnePlus 7T entrenando en el gimnasio. El panel se quedó en negro y el táctil solo responde en parte. Por dentro sigue siendo un Snapdragon 855+ con 8 GB de RAM, Wi-Fi y batería propia: hardware de sobra para servicios pequeños.

Eso es lo que quiero darle: DNS dinámico, un DNS que bloquee publicidad, un servidor web sencillo. El hardware no era el obstáculo. El obstáculo es que casi todo lo que hay que hacer para llegar ahí (desbloquear el bootloader, cambiar el sistema, activar la depuración) da por hecho que ves la pantalla y que puedes tocarla. Este artículo cuenta cómo se hace cuando no.

!!! warning "Un solo móvil y una sola compilación"
    Todo lo que cuento está hecho en un único OnePlus 7T europeo (HD1903, `hotdogb` en LineageOS) con la compilación `24.0-20261204-NIGHTLY`. Lo que falla aquí puede no fallar en otra compilación, y al revés. Esto es el recorrido; los scripts y el detalle de cada parche están en páginas técnicas aparte, enlazadas en cada sección.

## 📋 Tabla de Contenidos

- [Cómo queda al final](#como-queda-al-final)
- [Trabajar sin ver](#trabajar-sin-ver)
- [El desbloqueo a ciegas](#el-desbloqueo-a-ciegas)
- [La pantalla externa, otra vez](#la-pantalla-externa-otra-vez)
- [LineageOS 24.0 y el vídeo que desaparece](#lineageos-240-y-el-video-que-desaparece)
- [Meter el acceso dentro de las imágenes](#meter-el-acceso-dentro-de-las-imagenes)
- [Lo que falló por el camino](#lo-que-fallo-por-el-camino)
- [Homedroid: el servidor](#homedroid-el-servidor)
- [Preparado para vivir enchufado](#preparado-para-vivir-enchufado)
- [Lo que se paga](#lo-que-se-paga)
- [Lo que viene](#lo-que-viene)
- [Referencias](#referencias)

## Cómo queda al final

Antes del recorrido, el resultado, para que sepas si te interesa seguir leyendo:

- El móvil vive enchufado, sin SIM, en modo avión y con el Wi-Fi encendido.
- Lleva LineageOS 24.0 (Android 17) y Homedroid 1.0.0, que mantiene en marcha un servidor SSH y un servidor web Caddy.
- La batería no pasa del 80 % de carga.
- Se administra por SSH y, cuando hace falta ver la interfaz, por ADB con `scrcpy`. La pantalla del móvil no se usa para nada.
- En reposo, la CPU ronda el 0,7 %, a unos 31 °C, con la batería a unos 25 °C y unos 4,4 GB de RAM libres de los 7,26 GB útiles.

## Trabajar sin ver

Lo que más me costó de todo el proyecto no fue ningún comando: fue activar funciones del móvil sin poder verlo. Cada paso que en un tutorial es «pulsa aquí» se convierte en un problema propio.

El primer muro apareció antes de tocar nada. Con OxygenOS 11 la depuración USB estaba activada, pero mi ordenador no estaba autorizado. La primera vez que un ordenador se conecta por ADB, Android pregunta en la pantalla si confías en él, y hasta que aceptas no hay `adb shell` ni nada que se apoye en él.

Primero probé con un adaptador de USB-C a HDMI y un monitor. Veía el aviso, pero no podía aceptarlo: con el táctil roto, el botón no respondía. Acabé conectando una pantalla táctil externa por USB-C, y con ella, por fin, acepté.

![La pantalla táctil externa mostrando el gestor de archivos del OnePlus 7T](oneplus7t-pantalla-externa.jpg){width=50%}

*La pantalla táctil externa por USB-C, con OxygenOS 11: con ella autoricé el ordenador para ADB.*

Con el ordenador autorizado ya funcionaba [scrcpy](https://github.com/Genymobile/scrcpy), que trae la pantalla del móvil a una ventana del ordenador y manda el ratón y el teclado de vuelta:

```bash
scrcpy --stay-awake --turn-screen-off --no-audio
```

Con esa ventana hice tres cosas antes de romper nada:

1. **Hacer sitio.** Desinstalé 88 aplicaciones y pasé de 17 GB libres a 57 GB, que hacían falta para la actualización a Android 12.
2. **Copiar.** Todo el almacenamiento interno a un SSD externo: 11 376 ficheros, 27,8 GB. No es un paso opcional, porque desbloquear el bootloader borra el móvil entero.
3. **Actualizar.** La OTA oficial a OxygenOS 12, porque LineageOS se instala en este modelo sobre el firmware de Android 12.

## El desbloqueo a ciegas

El desbloqueo del bootloader se pide desde el ordenador:

```bash
fastboot flashing unlock
```

Pero se confirma en el móvil, en un menú que se recorre con los botones de volumen y se acepta con el de encendido. En modo bootloader no hay Android arrancado, así que `scrcpy` no sirve: el menú está ahí y no se ve. Lo confirmé a ciegas, con una pulsación de volumen abajo y una de encendido.

Funcionó, y trajo el problema siguiente. Desbloquear borra `/data`, y con `/data` se va la depuración USB. Me quedé con un móvil recién borrado, parado en el asistente de bienvenida, con la pantalla en negro y sin ADB.

## La pantalla externa, otra vez

Volví a la pantalla táctil externa, ahora con OxygenOS 12, y con ella rehíce lo que el borrado se había llevado:

1. Activar las opciones de desarrollador.
2. Activar la depuración inalámbrica y emparejar el ordenador con `adb pair` por Wi-Fi.
3. Recuperar, desde ahí, el acceso por ADB con el cable USB.

Con ADB de vuelta, ya podía instalar LineageOS.

## LineageOS 24.0 y el vídeo que desaparece

La instalación en sí fue la parte más convencional. Por `fastboot` se graban `boot`, `dtbo`, `vbmeta` (con `--disable-verity --disable-verification`) y `recovery`; después, desde el recovery, se envía el zip de LineageOS con `adb sideload`. Encima instalé NikGapps Core, el paquete mínimo de servicios de Google, también por `sideload` y con otra confirmación a ciegas: el recovery pregunta si aceptas un paquete que no lleva su firma.

La sorpresa llegó al arrancar. En LineageOS 24.0, al menos en esta compilación y en este móvil, la salida de vídeo por USB-C no da imagen. La pantalla externa que me había sacado del apuro dos veces en OxygenOS dejaba de servir.

Eso cambia las reglas. Si cualquier cosa volvía a borrar `/data`, me quedaría otra vez sin ADB y, esta vez, sin forma de recuperarlo desde fuera.

## Meter el acceso dentro de las imágenes

La salida fue que el móvil arrancase ya con ADB abierto para mi ordenador, sin que nadie tuviera que aceptar nada en una pantalla. Eso no se configura: se construye. Hay que extraer las particiones del zip de LineageOS, modificarlas y grabar las modificadas. Lo hice en un contenedor Docker con Ubuntu 24.04 y cuatro herramientas: `payload-dumper`, `e2fsprogs`, `lz4` y `cpio`.

Toqué tres imágenes:

| Imagen | Qué cambia | Para qué |
|---|---|---|
| **product** | La clave pública de ADB de mi ordenador en `/product/etc/security/adb_keys`, y tres propiedades: `persist.sys.usb.config=mtp,adb`, `ro.setupwizard.mode=DISABLED` y `ro.adb.secure=0` | Que el sistema arranque con ADB activo, mi ordenador ya autorizado y sin asistente de bienvenida |
| **system_ext** | `ro.adb.secure=0` | En LineageOS 24.0, el `ro.adb.secure=1` que manda sale de esta partición; cambiarlo solo en `product` no bastaba |
| **recovery** | `ro.adb.secure=0`, `ro.debuggable=1` y la misma clave, dentro del ramdisk | ADB con root en el recovery sin tocar un botón. Es la red de seguridad si el sistema no arranca |

El detalle de cada cambio y los scripts completos están en [ADB sin pantalla: parchear product y system_ext](oneplus7t_adb_sin_pantalla.md) y en [Recovery con ADB root](oneplus7t_recovery_adb_root.md).

No salió a la primera.

## Lo que falló por el camino

| Tropiezo | Causa | Arreglo |
|---|---|---|
| Bucle de arranque | Había puesto `ro.debuggable=1` en `system`. En Android 17 eso rompe el arranque | No tocar `system`. `ro.debuggable=1` va solo en el recovery |
| Con `/data` recién borrado, el USB arrancaba solo como MTP, sin ADB | El modo de USB que elige el sistema al arrancar (`sys.usb.configfs=2`) no levantaba ADB | Un fichero de `init` en `product` que, al terminar el arranque, cambia a `sys.usb.configfs=1` y activa ADB |
| `/data` en el formato equivocado | `fastboot -w` formatea en f2fs, y LineageOS 24.0 monta `userdata` como ext4 en este modelo | Formatear `userdata` y `metadata` en ext4 desde el recovery |
| Error `set_policy_failed:/data/misc` | Crear `/data/misc` a mano antes del primer arranque choca con el cifrado por ficheros | No crear nada en `/data` antes del primer arranque |
| Arranca, pero sin lanzador ni botones de navegación | Al saltarse el asistente, Android se queda con `device_provisioned=0` y `user_setup_complete=0` | Marcar el móvil como configurado por ADB |

El último tiene un arreglo corto, y se queda guardado en `/data`:

```bash
adb shell settings put global device_provisioned 1
adb shell settings put secure user_setup_complete 1
adb shell settings put global development_settings_enabled 1
adb shell settings put global adb_enabled 1
adb shell pm disable-user --user 0 org.lineageos.setupwizard
```

## Homedroid: el servidor

Con Android arrancando solo y ADB estable, faltaba lo que da sentido a todo: el servidor. Elegí [Homedroid](https://github.com/sudiptacmd/homedroid), una aplicación libre (GPL-3.0) que convierte un Android en servidor doméstico sin root y sin Termux. Se instala un APK, se arranca y ofrece un panel web desde el que se activan módulos. Las aplicaciones de Linux corren en Alpine bajo proot.

La elegí porque simplifica todo el proceso: en lugar de montar y vigilar cada servicio a mano, hay un supervisor que los arranca, los reinicia si caen y guarda sus registros. Lo que hice:

1. Instalar la versión 1.0.0 con `adb install`.
2. Comprobar que Android la tiene excluida del ahorro de batería, para que no la duerma.
3. Comprobar los dos servicios base: `sshd` y `caddy` en marcha, con cero reinicios. El SSH de Homedroid solo acepta clave pública.
4. Activar su servidor MCP, que viene apagado y lleva un token propio. Comprobé que responde y que funcionan tres herramientas: `get_status`, `list_services` y `get_service_logs`. Si MCP te suena a nuevo, lo cuento en [MCP y FastMCP](../ai/mcp_fastmcp.md).

![Panel web de Homedroid en el OnePlus 7T: carga de CPU, temperatura, batería, memoria, almacenamiento y los dos servicios en marcha](oneplus7t-homedroid-panel.png)

*El panel de Homedroid con el móvil en reposo y los dos servicios en marcha. La dirección de la red local está tapada.*

Hay una segunda razón para elegirlo. Es un proyecto que crece deprisa (la 1.0.0 salió el 6 de diciembre de 2026 y la 1.1.0 dos días después) y quiero empezar a aportar desde [mi fork](https://github.com/rasty94/homedroid).

## Preparado para vivir enchufado

Un móvil no está pensado para pasar años conectado al cargador. Estos son los ajustes que le hice:

- **Carga limitada al 80 %.** Una batería al 100 % y enchufada todo el día se degrada y puede hincharse. Homedroid avisa de que no puede limitar la carga sin root. LineageOS sí puede: trae un control de carga, y lo dejé con un límite fijo del 80 %.
- **Modo avión con Wi-Fi.** No hay SIM, así que la radio móvil sobra.
- **Actualizador de LineageOS desactivado.** Una actualización automática sobrescribiría las imágenes modificadas y me dejaría sin acceso. Tiene un coste, que cuento abajo.
- **Fuera lo que no hace falta.** La copia de seguridad Seedvault, el reproductor Twelve, la sincronización de calendario y contactos y las alertas de difusión móvil.
- **Animaciones a cero**, para que la interfaz vaya más fluida por `scrcpy`.

Los comandos de cada ajuste están en [Android enchufado 24/7](oneplus7t_ajustes_24x7.md).

## Lo que se paga

Este montaje cambia seguridad por comodidad, y conviene decirlo claro:

- **ADB sin autorización.** Con `ro.adb.secure=0`, cualquiera que conecte un cable USB tiene una shell en el móvil. En el recovery, además, como root.
- **Bootloader desbloqueado y verificación desactivada.** Nada comprueba que el sistema que arranca sea el que debería.
- **Sin actualizaciones automáticas.** Los parches de seguridad pasan a ser trabajo manual: bajar la compilación nueva, volver a modificar las imágenes y grabarlas.

Lo acepto porque es un móvil recién borrado, sin SIM, que vive enchufado en casa. No lo haría con un móvil que saliera a la calle.

## Lo que viene

- **Los servicios.** DNS dinámico, DNS con bloqueo de publicidad y un servidor web sencillo. Todavía no los he desplegado. Homedroid trae módulos para ello, con un límite que ya conozco por su documentación: una aplicación sin root no puede abrir el puerto 53, así que su AdGuard Home responde en el 1053. El DNS en casa lo trato en [DNS propio](../networking/dns_selfhosted.md).
- **Aportar a Homedroid** desde mi fork.

## Referencias

- [ADB sin pantalla: parchear product y system_ext](oneplus7t_adb_sin_pantalla.md)
- [Recovery de LineageOS con ADB root](oneplus7t_recovery_adb_root.md)
- [Android enchufado 24/7: los ajustes por ADB](oneplus7t_ajustes_24x7.md)
- [LineageOS para el OnePlus 7T (`hotdogb`)](https://wiki.lineageos.org/devices/hotdogb/)
- [Descargas de LineageOS para `hotdogb`](https://download.lineageos.org/devices/hotdogb)
- [Homedroid](https://github.com/sudiptacmd/homedroid)
- [Mi fork de Homedroid](https://github.com/rasty94/homedroid)
- [scrcpy](https://github.com/Genymobile/scrcpy)
- [NikGapps](https://nikgapps.com/)
