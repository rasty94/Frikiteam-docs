---
title: "Mete un servidor sin navegador en NetBird y que caiga en el grupo correcto"
description: "Claves de registro de NetBird: de un solo uso o reutilizables, con grupo asignado, y lo que pasa cuando las revocas."
updated: 2026-12-26
---

El alta normal en NetBird es cómoda: ejecutas `netbird up`, se abre el navegador, inicias sesión y la máquina ya está dentro. En un VPS al que entras por SSH, en una instalación automatizada o en un contenedor no hay navegador ni nadie delante para hacer clic.

Para eso están las [claves de registro](https://docs.netbird.io/manage/peers/register-machines-using-setup-keys) (*setup keys*). Las creas en el panel, en *Settings → Setup Keys*, y la máquina se presenta con ellas.

## Qué clave crear

Antes de pulsar el botón decides tres cosas.

La primera es si es de un solo uso o reutilizable. Para un servidor que montas a mano, de un solo uso: si la clave se queda en un historial o en un chat, ya no sirve a nadie. La reutilizable tiene sentido cuando un guion o Ansible da de alta máquinas, y entonces es un secreto como cualquier otro y se guarda como tal.

La segunda es cuándo caduca. El diálogo propone 7 días. Puedes dejar el campo vacío y que no caduque nunca, que es justo lo que yo evitaría en una clave reutilizable.

La tercera es la que más trabajo ahorra: los grupos asignados. Si la clave lleva el grupo `servers`, todo lo que se registre con ella entra ya en ese grupo y hereda sus políticas de acceso. Solo afecta a las altas nuevas; editar la clave después no mueve las máquinas que ya están.

Hay además una opción de *peers efímeros*, pensada para contenedores y trabajos de usar y tirar: NetBird los borra cuando llevan más de 10 minutos desconectados. No la marques para un servidor, o desaparecerá tras un mantenimiento largo.

## En el servidor

```bash
curl -fsSL https://pkgs.netbird.io/install.sh | sh
```

Escribir la clave en la línea de comandos la deja en el historial del intérprete. El cliente admite leerla de un fichero:

```bash
sudo install -m 600 /dev/null /root/netbird.key
sudoedit /root/netbird.key   # pega la clave y guarda
sudo netbird up --setup-key-file /root/netbird.key
sudo rm /root/netbird.key
netbird status
```

Si el servidor de gestión es tuyo, añade `--management-url https://netbird.example.com`. Sin eso, el cliente intenta registrarse en la nube de NetBird.

En un contenedor se usa la variable `NB_SETUP_KEY` con la imagen [`netbirdio/netbird`](https://docs.netbird.io/get-started/install/docker). Guarda su estado en un volumen; si no, cada recreación es una máquina nueva y gasta otra alta.

## Revocar no desconecta

Este es el detalle que conviene tener claro el día que se filtra una clave. Revocarla, o que caduque, impide altas nuevas, pero las máquinas que ya se registraron con ella [siguen conectadas](https://docs.netbird.io/manage/peers/register-machines-using-setup-keys). Si sospechas que alguien la usó, revisa la lista de peers y borra los que no reconozcas.

Tampoco les afecta la [caducidad periódica de sesión](https://docs.netbird.io/manage/settings/enforce-periodic-user-authentication), que solo se aplica a las máquinas dadas de alta con un inicio de sesión interactivo. Es lo que quieres en un servidor, y también significa que esa máquina sigue dentro hasta que tú la saques.

## El grupo solo sirve si las políticas lo usan

NetBird crea una [política `Default`](https://docs.netbird.io/manage/access-control) que permite que todo hable con todo. Mientras exista, meter el servidor en `servers` no restringe nada. Escribe las políticas que necesitas entre grupos, comprueba que funcionan y entonces borra la de por defecto. Tienes un [ejemplo para dejar el SSH solo a los administradores](compare.md).

Todo esto sale de la documentación y del código del cliente, sin haberlo ejecutado en un servidor.

## Para seguir

- [Instalación, arranque y contenedores](https://docs.frikiteam.es/doc/networking/netbird/)
- [Cuando el peer aparece conectado y no responde](troubleshooting.md)
- [Cómo medir si va directo o por relay](tailscale_netbird_performance.md)
