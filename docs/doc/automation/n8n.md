---
title: "n8n: alta de usuarios y un bot de Telegram sin escribir código"
description: "Automatizar sin escribir código con n8n: un flujo real de alta de usuario que crea la cuenta en Google Workspace, Jira y Slack según su rol."
tags: ['automation', 'devops']
updated: 2026-12-28
difficulty: beginner
estimated_time: 3 min
category: DevOps
status: published
last_reviewed: 2026-12-26
prerequisites: ["Ninguno"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# n8n: alta de usuarios y un bot de Telegram sin escribir código

## Automatizar sin bloquearse en el primer paso

Hoy en día acabamos buscando automatizar lo máximo posible y en muchos casos nos bloqueamos porque es una tarea compleja con una curva de aprendizaje larga.

n8n (junto con otras soluciones que comentaremos en otro momento) viene a resolver justo eso, simplificando los procesos y permitiendo representar de manera gráfica las automatizaciones que queremos montar.

## Ejemplo práctico: alta de usuarios en Google Workspace, Jira y Slack

![Flujo en n8n de alta de usuario: formulario inicial, creación de cuenta en Google Workspace, bifurcación según si es manager en Jira y alta en Slack](n8n-alta-usuarios.png)

Aquí tenemos un flujo muy sencillo pero muy útil en el día a día:

1. Recoge los datos desde un formulario de alta de usuario.
2.  Crea el usuario en Google Workspace.
3.  Crea el usuario en Jira según su rol:
    - Si es manager → Admin.
    - Si no es manager → Miembro.
4.  Crea el usuario en Slack y actualiza su perfil con los valores adecuados.

¿Sencillo, no? Este simple flujo aplicado en un área de soporte agiliza enormemente el trabajo: dándole a la gente de RRHH un formulario pueden lanzar el alta de nuevos trabajadores sin tickets repetitivos. Yo he estado en soporte y todo lo que puedas agilizar es un mundo.

## Un paso más: flujos con IA desde Telegram

![Flujo en n8n con Telegram e IA: preprocesado de comandos, selección de rama para chat o generación de imágenes con GPT/DALL-E y envío de respuesta](n8n-telegram-ia.png)

Este segundo flujo está enfocado al manejo a través de Telegram y enruta distintas operaciones hacia un modelo u otro según el comando recibido en el chat (modo conversacional, bienvenida o generación de imágenes), con manejo de error para comandos no soportados.

## Cómo probarlo en tu propio servidor

Lo mejor es que puedes alojarlo en tu propia infraestructura con la Community Edition, que es gratuita. Tienes dos caminos: el despliegue oficial con Docker o, si usas Proxmox VE, el script de la comunidad. Si prefieres no mantenerlo tú, n8n también ofrece planes gestionados.

En próximos artículos exploraremos ejemplos aplicados a casos habituales del día a día.

¡Espero que os haya resultado interesante!

## Referencias

- [Despliegue oficial de n8n con Docker Compose](https://docs.n8n.io/deploy/host-n8n/install-options/install-using-docker-compose)
- [Planes y licencia de n8n](https://n8n.io/pricing/)
- [Script de n8n para Proxmox VE (Community Scripts)](https://community-scripts.org/scripts/n8n)
