---
title: "Tailscale o NetBird: antes de comparar velocidades, mira por dónde va el tráfico"
description: "Cómo medir Tailscale y NetBird en tus propias máquinas sin engañarte: conexión directa o relay, una VPN cada vez y los comandos justos"
updated: 2026-12-26
---

Tienes dos máquinas, una en casa y otra en un VPS, y quieres unirlas con una malla. Has acotado la elección a Tailscale y NetBird, y la pregunta sale sola: ¿cuál va más rápido?

No te voy a dar una tabla. Una cifra medida entre dos máquinas que no son las tuyas depende de su hardware, de su kernel y de la ruta que había entre ellas ese día. Lo que sí puedes hacer en una tarde es medirlo en las tuyas, y hay un par de trampas que conviene conocer antes.

## Los dos usan WireGuard, pero no igual

Como el cifrado por debajo es WireGuard en ambos, es tentador pensar que el resultado será idéntico. En Linux hay una diferencia de partida: Tailscale usa [`wireguard-go`](https://tailscale.com/blog/more-throughput), la implementación en espacio de usuario, mientras que NetBird [usa el módulo del kernel](https://github.com/netbirdio/netbird/blob/main/client/iface/iface_new_linux.go) si está disponible y cae al espacio de usuario si no lo está.

No saques de ahí quién gana. Tailscale ha dedicado trabajo a optimizar su camino en espacio de usuario y en el artículo enlazado explica cómo llegó a superar al módulo del kernel en el hardware con el que probó. Tu hardware puede contar otra historia.

## La primera trampa: el relay

Cuando las dos máquinas consiguen hablarse directamente, el tráfico va de una a otra. Cuando un NAT o un cortafuegos lo impiden, pasa por un intermediario: en Tailscale, un [peer relay o un servidor DERP](https://tailscale.com/kb/1232/derp-servers); en NetBird, su [servicio Relay](https://docs.netbird.io/about-netbird/how-netbird-works), que desde la versión 0.29.0 va por WebSocket y sustituye al TURN de antes.

Un salto por un relay añade distancia y comparte ancho de banda. Si mides una herramienta en directo y la otra retransmitida, estás midiendo tu red. Compruébalo antes de nada:

```bash
tailscale ping <peer>      # indica si responde directo o por relay
netbird status -d          # "Connection type: P2P" o "Relayed"
```

Si una de las dos sale retransmitida, ese es el problema que merece tu tiempo. Arreglar la conexión directa (reglas de salida UDP, NAT del router) suele importar más que la elección de herramienta.

## La segunda trampa: tenerlas encendidas a la vez

Instalar las dos en la misma máquina para comparar parece lo más cómodo. El problema es que ambas reparten direcciones del rango `100.64.0.0/10`, y Tailscale [descarta en Linux el tráfico de ese rango](https://tailscale.com/kb/1105/other-vpns) que no entre por su propia interfaz. Puedes acabar con NetBird aparentemente roto, o midiendo una ruta que no es la que crees.

Instala las dos si quieres, pero conecta una, mide, desconéctala (`tailscale down` o `netbird down`) y conecta la otra.

## Qué medir

Me quedaría con tres cosas: latencia, throughput y CPU. En el otro extremo deja un `iperf3 -s` escuchando y en este lanza:

```bash
ping -c 20 <ip-del-peer>              # latencia
iperf3 -c <ip-del-peer> -t 30         # TCP, un flujo
iperf3 -c <ip-del-peer> -t 30 -P 10   # TCP, diez flujos
iperf3 -c <ip-del-peer> -t 30 -R      # sentido inverso
```

Mientras corre, abre `mpstat -P ALL 1` (viene en el paquete `sysstat`) en los dos equipos. En un VPS pequeño o en una Raspberry Pi es fácil que el límite lo ponga un núcleo saturado antes que la conexión, y eso solo se ve mirando la CPU por separado.

Repite la tanda varias veces, en horas parecidas, y apunta la versión de cada cliente, el kernel y si la conexión era directa. Con esos datos al lado, el número vale para algo dentro de seis meses.

## Y después, decidir

Si las dos te dan la latencia y el throughput que tu uso necesita, el rendimiento deja de ser criterio. Ahí pesan otras preguntas: quién quieres que opere el plano de control, con qué proveedor de identidad entra la gente y qué te dejan expresar las reglas de acceso.

Si tener el plano de control en tu casa es un requisito, yo empezaría por NetBird, porque el propio proyecto publica sus servidores. En Tailscale ese camino pasa por Headscale, un proyecto independiente. Si no quieres administrar nada y solo entrar a tus máquinas, el servicio gestionado de cualquiera de los dos te vale, y la prueba de una tarde te dirá si hay alguna diferencia en tu red.

Los comandos salen de la documentación y no están probados de principio a fin: pásalos antes por una máquina de pruebas.

## Para seguir

- [Scripts y metodología completa](https://docs.frikiteam.es/doc/networking/tailscale_netbird_performance/)
- [Comparativa de Tailscale, NetBird y ZeroTier](vpn_overlay_comparison.md)
