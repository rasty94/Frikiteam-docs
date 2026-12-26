---
title: "Repartir un /24 entre redes de tamaños distintos con VLSM"
description: "El orden en que hay que asignar las subredes, un ejemplo completo con sus rangos y las direcciones que no puedes usar aunque salgan en la cuenta."
updated: 2026-12-26
---

Te dan la red `192.168.1.0/24` y cinco grupos que meter en ella: 50 equipos en administración, 25 en ventas, 12 en desarrollo, 5 servidores y un enlace entre dos routers. Si la partes en trozos iguales, no sale. Cinco trozos obligan a hacer ocho de 32 direcciones, y en 32 no caben los 50 de administración.

La salida es dar a cada grupo una subred de su medida. Eso es VLSM, máscaras de longitud variable.

## Elige el tamaño

Una subred siempre tiene un número de direcciones que es potencia de dos, y en una LAN normal se pierden dos: la de red y la de broadcast. Para cada grupo, busca el primer tamaño en el que quepan sus equipos.

| Grupo | Necesita | Prefijo | Equipos que admite |
|---|---|---|---|
| Administración | 50 | /26 | 62 |
| Ventas | 25 | /27 | 30 |
| Desarrollo | 12 | /28 | 14 |
| Servidores | 5 | /29 | 6 |
| Enlace | 2 | /30 | 2 |

Cuenta también la puerta de enlace, que ocupa una dirección, y lo que vaya a crecer. Con 6 huecos para 5 servidores, la puerta de enlace ya te deja sin margen, y ahí yo pediría un /28.

## Reparte de mayor a menor

Este es el paso que evita los solapes. Una subred tiene que empezar en un múltiplo de su tamaño. Si colocas primero las grandes, cada una de las siguientes cae sola en una frontera válida y no quedan huecos en medio.

| Grupo | Subred | Primera y última útil | Broadcast |
|---|---|---|---|
| Administración | 192.168.1.0/26 | .1 a .62 | .63 |
| Ventas | 192.168.1.64/27 | .65 a .94 | .95 |
| Desarrollo | 192.168.1.96/28 | .97 a .110 | .111 |
| Servidores | 192.168.1.112/29 | .113 a .118 | .119 |
| Enlace | 192.168.1.120/30 | .121 y .122 | .123 |

Te queda libre desde la `.124` hasta el final: un `192.168.1.124/30` y un `192.168.1.128/25` entero. Apúntalo como reserva. Es mucho más fácil añadir una red ahí que renumerar una que ya está en uso.

## Cuándo la cuenta cambia

En un enlace punto a punto puedes usar un `/31`, con sus dos direcciones útiles, si los dos equipos lo admiten ([RFC 3021](https://www.rfc-editor.org/rfc/rfc3021)). En la nube ocurre lo contrario: AWS [reserva cinco direcciones en cada subred](https://docs.aws.amazon.com/vpc/latest/userguide/subnet-sizing.html), las cuatro primeras y la última, así que la tabla de arriba se te queda corta.

## Que lo calcule Python

El módulo `ipaddress` viene con Python y hace el reparto en unas líneas. Este trozo ordena los grupos, elige el prefijo y se detiene si no caben:

```python
import ipaddress

base = ipaddress.ip_network("192.168.1.0/24")
grupos = {"administracion": 50, "ventas": 25, "desarrollo": 12,
          "servidores": 5, "enlace": 2}

inicio = base.network_address
for nombre, equipos in sorted(grupos.items(), key=lambda g: g[1], reverse=True):
    bits = (equipos + 1).bit_length()  # sitio para la red y el broadcast
    red = ipaddress.ip_network(f"{inicio}/{32 - bits}")
    if not red.subnet_of(base):
        raise ValueError(f"No caben las subredes en {base}")
    print(nombre, red)
    inicio = red.broadcast_address + 1
```

Sirve como comprobación de lo que has hecho a mano. No tiene en cuenta puertas de enlace ni crecimiento: súmalos a cada grupo antes de ejecutarlo.

## Para seguir

Antes de escoger la red base, repasa los [rangos de IP reservados](reserved_ip_ranges.md). La versión con las fórmulas y el detalle de cada subred está en la [página de VLSM de la documentación](https://docs.frikiteam.es/doc/networking/vlsm_profundidad/).
