---
title: "Llega a toda la red de casa instalando Tailscale en una sola máquina"
description: "Un subnet router para alcanzar desde fuera la impresora, el NAS o el router, con los tres pasos que suelen faltar cuando no responde."
updated: 2026-12-26
---

Estás fuera y necesitas entrar en el panel del router de casa, o imprimir algo, o abrir la web de un aparato que lleva años enchufado. En ninguno de ellos puedes instalar una VPN. En la mini PC que tienes encendida al lado, sí.

Tailscale llama a eso un *subnet router*: una máquina de tu red que se apunta a tu tailnet (así se llama tu red privada en Tailscale) y anuncia que a través de ella se llega al resto. Montarlo es corto, pero tiene varios pasos en sitios distintos y, si te saltas uno, sencillamente no responde nada.

## En la máquina que se queda en casa

Instala Tailscale y date de alta. El segundo comando te da un enlace para iniciar sesión:

```bash
curl -fsSL https://tailscale.com/install.sh | sh
sudo tailscale up
```

Para reenviar tráfico ajeno, el kernel tiene que tener activado el reenvío de IP:

```bash
echo 'net.ipv4.ip_forward = 1' | sudo tee -a /etc/sysctl.d/99-tailscale.conf
echo 'net.ipv6.conf.all.forwarding = 1' | sudo tee -a /etc/sysctl.d/99-tailscale.conf
sudo sysctl -p /etc/sysctl.d/99-tailscale.conf
```

Con eso la máquina pasa a poder encaminar, así que mira qué hace tu cortafuegos con el tráfico reenviado. La [guía de subnet routers](https://tailscale.com/docs/features/subnet-routers) recomienda que lo deniegue por defecto y, si usas `firewalld`, pide activar el enmascaramiento.

Ahora anuncia tu red. Cambia el rango por el tuyo:

```bash
sudo tailscale set --advertise-routes=192.168.10.0/24
```

## En el panel

Anunciar no basta. La ruta queda pendiente hasta que la apruebas en la consola de administración: en *Machines*, busca la máquina, que aparecerá con la insignia de subredes, revisa sus rutas y actívalas.

Ya que estás ahí, desactiva la caducidad de su clave. Por defecto las claves [caducan a los 180 días](https://tailscale.com/docs/features/access-control/key-expiry) y hay que volver a iniciar sesión. En tu portátil es una molestia menor. En la puerta de entrada a tu casa significa descubrirlo estando lejos.

## En el equipo desde el que entras

Windows, macOS o el móvil usan las rutas sin más. Linux no: por defecto solo ve las direcciones de Tailscale, y hay que pedirle que acepte las subredes.

```bash
sudo tailscale set --accept-routes
```

Prueba desde fuera de casa, por ejemplo con los datos del móvil, contra la IP local de un aparato: `ping 192.168.10.1`. Probarlo desde el wifi de casa no demuestra nada, porque llegarías igual sin VPN.

Una pega que no tiene que ver con Tailscale: si la red en la que estás usa el mismo rango que la tuya, algo muy fácil con `192.168.1.0/24`, el equipo no sabe a cuál de las dos te refieres. Si puedes elegir, pon en casa un rango poco común.

## Quién puede pasar

Una tailnet nueva deja que todos los dispositivos hablen con todo. Si la compartes con más gente, acabas de darles tu red local entera. Antes de invitar a nadie, limita en la política quién llega a ese rango. La [misma regla escrita en las tres mallas habituales](compare.md) te sirve de punto de partida.

## No lo confundas con el exit node

El subnet router da acceso a una red concreta. El [exit node](https://tailscale.com/docs/features/exit-nodes) saca **todo** tu tráfico de internet por la máquina de casa, que es lo que quieres en el wifi de un hotel. Se anuncia parecido, con el reenvío de IP ya activado:

```bash
sudo tailscale set --advertise-exit-node
```

Se aprueba también en el panel, y en cada cliente se elige cuándo usarlo. En Linux es `sudo tailscale set --exit-node=<ip-del-exit-node>`, y se quita dejando el valor vacío.

Los comandos salen de la documentación oficial y están sin probar en una máquina.

## Para seguir

- [La instalación y sus opciones, incluidos los contenedores](https://docs.frikiteam.es/doc/networking/tailscale/)
- [Cuando aparece conectado y no llegas](troubleshooting.md)
- [Tailscale, NetBird o ZeroTier: quién manda en tu red](vpn_overlay_comparison.md)
