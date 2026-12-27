---
title: "OPNsense, pfSense, CHR o VyOS: cómo elegir router virtual sin darle mil vueltas"
description: "Cuatro routers virtuales, una pregunta para descartar dos y una prueba de rendimiento sencilla para decidir entre los que queden."
updated: 2026-12-26
---

Tienes un hipervisor, dos redes que separar y una tarde libre para montar el router. Buscas cuál poner y sales con cuatro nombres, veinte tablas comparativas y la misma duda con la que entraste.

La mayor parte de esas tablas sobra. Los cuatro hacen NAT, cortafuegos, VPN y enrutamiento dinámico. Lo que de verdad cambia es cómo vas a trabajar con él cada día. Yo he llegado a usar tres: OPNsense, VyOS y MikroTik.

## La pregunta que descarta la mitad

¿Quieres una interfaz web o quieres que la configuración sea texto?

Si quieres web, con sus listas de reglas y sus botones, te quedas entre OPNsense y pfSense. Los dos están basados en FreeBSD y usan `pf`, así que se parecen mucho. Si prefieres escribir comandos, guardar la configuración en Git y aplicarla con un script, mira VyOS, que es Linux con FRR para el enrutamiento y una CLI declarativa.

MikroTik CHR queda en medio. Es RouterOS en una máquina virtual, con interfaz (WinBox y WebFig) y con una CLI muy completa.

## OPNsense o pfSense

Para un laboratorio en casa o una oficina pequeña empezaría por OPNsense: la interfaz es más moderna, tiene un buen catálogo de complementos y se actualiza a menudo. pfSense tiene a su favor los años, con una comunidad enorme y mucha documentación antigua, que cuando algo falla a deshoras se agradece. Si prefieres un aparato a una máquina virtual, un MikroTik hAP ac también me parece buena opción.

Con pfSense fíjate en qué edición descargas. Hay una comunitaria (CE) y otra comercial (Plus), con [calendarios de versiones distintos](https://docs.netgate.com/pfsense/en/latest/releases/versions.html), y no todo lo que leas vale para las dos.

Si ya manejas uno de los dos, quédate con él. Migrar por probar no suele compensar.

## La trampa de CHR

CHR tiene sentido si ya trabajas con equipos MikroTik o si lo tuyo es enrutamiento intenso, del tipo que hace un proveedor pequeño. Antes de montarlo, mira la licencia.

Recién instalado funciona en el nivel gratuito, sin caducidad, pero cada interfaz [envía como mucho 1 Mbit/s](https://manual.mikrotik.com/docs/getting-started/routeros-licensing/chr/chr-licensing/). Para aprender RouterOS va de sobra. Para que tu casa salga por él, no. Los niveles de pago son perpetuos (1 Gbit/s, 10 Gbit/s o sin límite) y se pueden probar 60 días.

## Cuándo VyOS

Cuando quieras saber qué cambió el martes pasado. En VyOS la configuración entera se puede volcar como una lista de órdenes, meterla en un repositorio y revisar cada cambio antes de aplicarlo. Con varios routers, o con BGP de por medio, eso pesa más que cualquier panel.

A cambio no hay nada que te lleve de la mano. Y la sintaxis ha cambiado entre versiones, así que un ejemplo encontrado por ahí puede no valer para la tuya. Para un primer router en casa, yo no empezaría por aquí salvo que justo quieras aprender esa forma de trabajar.

## Si dudas entre dos

Móntalos en el mismo hipervisor, con las mismas interfaces y los mismos recursos, y mide. Con `iperf3` de una red a la otra, atravesando el router, tienes lo básico:

```bash
# En una máquina de la red B
iperf3 -s

# En una máquina de la red A
iperf3 -c 192.168.20.10 -t 30 -P 4
```

Cambia la IP por la de tu servidor. Repite con la VPN levantada, que es donde la CPU suele sufrir, y haz tres pasadas de cada antes de creerte un número. Después provoca un fallo: apaga una interfaz, restaura una copia de la configuración en una máquina limpia. El router que sepas recuperar es el que te conviene.

## Antes de exponerlo

Sea cual sea, cambia las credenciales por defecto, deja la administración accesible solo desde la red de gestión, bloquea por defecto lo que entra por la WAN y guarda una copia de la configuración fuera de la máquina. Y prueba a restaurarla una vez, mientras todavía no corre prisa.

## Para seguir

Si te ha picado lo de la configuración como texto, sigue con [la guía de VyOS](vrouter_vyos.md). Para medir en serio hay una [plantilla de pruebas de rendimiento](vrouter_benchmark_template.md), y la tabla completa con criterios y objetivos está en la [página de vRouters de la documentación](https://docs.frikiteam.es/doc/networking/vrouters/).
