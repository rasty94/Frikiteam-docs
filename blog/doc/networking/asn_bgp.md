---
title: "Tu primera sesión BGP sin anunciar lo que no debes"
description: "Segundo operador o MetalLB en modo BGP: qué ASN usar, cómo filtrar lo que anuncias y lo que aceptas, y cómo comprobarlo antes de dar la sesión por buena."
updated: 2026-12-26
---

Un día las rutas estáticas dejan de bastar. Contratas un segundo operador, o quieres que MetalLB anuncie las IP de tu clúster a tu router, y de repente hay que hablar BGP.

El protocolo en sí arranca con pocas líneas. Lo delicado es que BGP se cree lo que le cuentan: si anuncias un prefijo que no es tuyo, o le pasas a un operador las rutas que aprendiste del otro, hay tráfico que empieza a ir por donde no debe. Por eso la configuración que merece la pena aprender es la que dice qué sale y qué entra.

## Qué número te pones

Cada red que participa es un Sistema Autónomo (AS) con un número, el ASN. Para un laboratorio o para hablar entre tus propios equipos usa uno privado: del 64512 al 65534, o del 4200000000 al 4294967294 si prefieres los de 32 bits ([RFC 6996](https://www.rfc-editor.org/rfc/rfc6996)). Para salir a Internet con dos operadores y tu propio direccionamiento necesitas un ASN público, que se pide a través de un registro regional (en Europa, RIPE).

Si la sesión es entre ASN distintos se llama eBGP; si es dentro del mismo, iBGP. Lo que sigue es eBGP.

## La configuración que yo pondría

Como ejemplo en Linux, [FRRouting](https://docs.frrouting.org/en/latest/bgp.html). Las direcciones son de documentación; cambia las tuyas. No está probada en un laboratorio: sale de la documentación de FRR.

```text
ip route 198.51.100.0/24 blackhole
!
router bgp 65001
 bgp router-id 192.0.2.10
 neighbor 203.0.113.1 remote-as 65002
 !
 address-family ipv4 unicast
  network 198.51.100.0/24
  neighbor 203.0.113.1 prefix-list MIS-PREFIJOS out
  neighbor 203.0.113.1 prefix-list DEL-OPERADOR in
  neighbor 203.0.113.1 maximum-prefix 10
 exit-address-family
!
ip prefix-list MIS-PREFIJOS seq 5 permit 198.51.100.0/24
ip prefix-list DEL-OPERADOR seq 5 permit 0.0.0.0/0
```

`MIS-PREFIJOS` deja salir tu bloque y nada más. `DEL-OPERADOR` acepta solo la ruta por defecto, que para muchas redes pequeñas es suficiente y te ahorra cargar la tabla completa de Internet. El `maximum-prefix` es la red de seguridad: si un día el otro lado te manda miles de rutas, la sesión se cae en lugar de tragárselas.

La primera línea parece sobrar y no sobra. La sentencia `network` puede exigir que el prefijo exista en la tabla de rutas antes de anunciarlo ([según versión y perfil](https://docs.frrouting.org/en/latest/bgp.html)), y la ruta a `blackhole` se lo da.

FRR, además, trae en su perfil tradicional la opción `bgp ebgp-requires-policy`, que sigue el [RFC 8212](https://www.rfc-editor.org/rfc/rfc8212): en una sesión eBGP sin filtro de entrada no acepta nada, y sin filtro de salida no anuncia nada. Si ves la sesión levantada y cero rutas, mira eso. No lo desactives para salir del paso.

Si usas BIRD, el equivalente es un `export where` concreto en el canal `ipv4`. Un `export all` hacia un operador es exactamente el error que intentas evitar.

## Comprobarlo desde dentro

Que la sesión esté establecida no dice nada sobre lo que está pasando por ella. Mira las dos cosas:

```bash
vtysh -c "show bgp summary"
vtysh -c "show bgp ipv4 unicast neighbors 203.0.113.1 advertised-routes"
```

En la primera, un número en la columna `State/PfxRcd` significa que la sesión está arriba y cuenta los prefijos recibidos. Una palabra como `Active` o `Idle` significa que no: revisa que haya conectividad IP, que el puerto TCP 179 no esté filtrado y que los dos ASN coincidan con lo que espera cada lado.

La segunda es la que yo miraría siempre antes de irme a casa. Tiene que salir tu prefijo y ninguno más.

## Lo que viene después

Los filtros protegen de tus errores y de los de tu vecino directo. Para los de gente más lejana existe RPKI, que permite a tu router comprobar si el AS que anuncia un prefijo está autorizado a hacerlo ([RFC 6811](https://www.rfc-editor.org/rfc/rfc6811)). Si tienes un bloque propio, crear su ROA en tu registro es lo primero; validar lo que recibes, lo segundo.

Con dos operadores entran además en juego `LOCAL_PREF`, para elegir por dónde sales, y el alargamiento de `AS_PATH`, para sugerir por dónde te entran. Yo lo dejaría para cuando las dos sesiones funcionen y estén filtradas.

## Para seguir

- [ASN y BGP en la documentación](https://docs.frikiteam.es/doc/networking/asn_bgp/), con atributos, comunidades y ejemplos para Cisco, Junos y BIRD
- [vRouters y firewalls virtuales](vrouters.md), para montar el laboratorio sin hardware
