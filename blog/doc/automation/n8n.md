---
title: "n8n: alta de usuarios y un bot de Telegram sin escribir código"
description: "Dos flujos de n8n explicados paso a paso, qué les falta para usarlos en serio y cómo tener n8n en tu propio servidor con Docker."
updated: 2026-12-28
---

Entra una persona nueva en la empresa. Alguien de RRHH abre un ticket y soporte crea la cuenta de correo, luego la de Jira, luego la de Slack, copiando los mismos datos tres veces. Yo he estado en soporte, y todo lo que puedas agilizar ahí es un mundo.

[n8n](https://n8n.io/) sirve para eso: dibujas los pasos en el navegador, unes unos con otros y él los ejecuta. Cada caja es un nodo que sabe hablar con un servicio, así que no hay que programar las conexiones.

## El alta de usuarios

![Flujo en n8n de alta de usuario: formulario inicial, creación de cuenta en Google Workspace, bifurcación según si es manager en Jira y alta en Slack](n8n-alta-usuarios.png)

Se lee de izquierda a derecha. RRHH rellena un formulario que publica el propio n8n, y al enviarlo se crea la cuenta en Google Workspace. A partir de ahí hay dos ramas. Una mira si la persona es manager y la da de alta en Jira como administradora o como miembro. La otra crea el usuario en Slack y completa su perfil.

Sin tickets y sin copiar nada. Para usarlo de verdad le añadiría dos cosas que no salen en el dibujo.

**Una puerta en el formulario.** Quien llega a esa dirección puede crear cuentas, y con una casilla, administradores de Jira. El nodo del formulario permite [pedir usuario y contraseña](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.formtrigger): actívalo, aunque la dirección solo la conozca RRHH.

**Un aviso cuando se quede a medias.** Si Slack falla, la cuenta de Google ya existe y nadie se entera hasta que la persona pregunta. En n8n se resuelve con otro flujo que empieza por [Error Trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.errortrigger) y manda un mensaje. Después lo eliges como flujo de error en los ajustes del primero. Solo salta en las ejecuciones automáticas, así que no lo verás actuar mientras pruebas a mano.

## El bot de Telegram

![Flujo en n8n con Telegram e IA: preprocesado de comandos, selección de rama para chat o generación de imágenes con GPT/DALL-E y envío de respuesta](n8n-telegram-ia.png)

Este segundo flujo empieza con un mensaje en Telegram. Prepara el texto, enseña el «escribiendo…» y mira qué comando ha llegado. Si es `/start`, saluda. Si es `/image`, pide una imagen a un modelo y la envía. Sin comando, conversa. Y si no reconoce lo que le piden, contesta con un error en lugar de callarse.

La última rama es la que se suele olvidar. Un bot que no responde parece roto, aunque esté funcionando.

Aquí hay dos detalles antes de publicarlo. Telegram solo envía los mensajes a una [dirección HTTPS](https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.telegramtrigger/common-issues), así que tu n8n tiene que ser accesible desde internet con un certificado. Y cualquiera que encuentre el bot puede usarlo: si detrás hay un modelo de pago, la factura es tuya. El disparador tiene la opción [Restrict User IDs](https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.telegramtrigger) para atender solo a quien tú digas.

## Tenerlo en tu servidor

La Community Edition es gratuita y se puede alojar en casa. Para probarla basta este `compose.yml`:

```yaml
services:
  n8n:
    image: n8nio/n8n:stable
    restart: unless-stopped
    ports:
      - "127.0.0.1:5678:5678"
    environment:
      TZ: Europe/Madrid
      GENERIC_TIMEZONE: Europe/Madrid
    volumes:
      - n8n_data:/home/node/.n8n

volumes:
  n8n_data:
```

```bash
docker compose up -d
```

Ábrelo en `http://localhost:5678` y crea la cuenta de administración. Tal cual, solo se llega desde la propia máquina, que para empezar es lo prudente. Lo he arrancado con n8n 3.7.6.

En ese volumen está todo: los flujos, las credenciales y la clave que las cifra. Entra entero en la copia de seguridad, porque con la base de datos y sin la clave tendrías que volver a escribir todas las contraseñas.

La [guía oficial con Docker Compose](https://docs.n8n.io/deploy/host-n8n/install-options/install-using-docker-compose) monta bastante más, porque incluye el asistente de IA. Una de sus piezas corre con privilegios sobre el equipo, y la propia guía pide una máquina dedicada. Si solo quieres flujos como estos, no la necesitas. En Proxmox VE tienes también el [script de la comunidad](https://community-scripts.org/scripts/n8n), y si prefieres no mantenerlo tú, hay [planes gestionados](https://n8n.io/pricing/).

## Por cuál empezar

Por uno que hoy hagas a mano, se repita cada semana y no rompa nada si sale mal. Un aviso en Telegram vale. El alta de usuarios es mejor dejarla para cuando ya sepas qué pasa cuando un flujo falla.

## Para seguir

Si quieres el bot con un modelo que corre en tu equipo, sin factura, está [un bot de Telegram que contesta con tu modelo local](../ai/chatbots_locales.md). La [página de n8n en la documentación](https://docs.frikiteam.es/doc/automation/n8n/) resume los dos flujos.
