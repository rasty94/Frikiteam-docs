---
title: "Un bot de Telegram que contesta con tu modelo local y solo te hace caso a ti"
description: "Un script corto que une Telegram con Ollama, sin abrir puertos, con memoria de la conversación y filtrado por usuario."
updated: 2026-12-26
---

Tienes un modelo funcionando en el equipo de casa y solo puedes usarlo sentado delante. Te gustaría preguntarle algo desde el móvil sin abrir puertos en el router ni montar una web.

Un bot de Telegram resuelve eso. El script corre junto a Ollama y es él quien va preguntando a Telegram si hay mensajes nuevos, así que desde fuera no entra ninguna conexión.

Conviene saber lo que sigue saliendo de casa. El modelo es local, pero tus preguntas y sus respuestas pasan por los servidores de Telegram, y los chats con bots no van cifrados de extremo a extremo. Para datos sensibles, este no es el camino.

## Antes del script

Necesitas [Ollama](ollama_basics.md) en marcha con un modelo descargado, por ejemplo `ollama pull llama3.2`. Después, en Telegram, abre [@BotFather](https://core.telegram.org/bots/features#botfather), manda `/newbot` y guarda el token que te da. Quien tenga ese token controla el bot.

También te hace falta tu identificador de usuario. Escribe cualquier cosa a tu bot y pide las [actualizaciones pendientes](https://core.telegram.org/bots/api#getupdates); tu número está en `message.from.id`:

```bash
curl "https://api.telegram.org/bot$TELEGRAM_TOKEN/getUpdates"
```

## El bot

Instala la librería [python-telegram-bot](https://python-telegram-bot.org/) en un entorno virtual:

```bash
python3 -m venv .venv
.venv/bin/pip install python-telegram-bot
```

Y guarda esto como `bot.py`:

```python
import os

import httpx  # viene con python-telegram-bot
from telegram import Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

OLLAMA = "http://localhost:11434/api/chat"
MODELO = "llama3.2"
YO = int(os.environ["TELEGRAM_USER_ID"])


async def responder(update: Update, context: ContextTypes.DEFAULT_TYPE):
    historial = context.chat_data.setdefault("historial", [])
    historial.append({"role": "user", "content": update.message.text})
    del historial[:-10]  # solo los últimos mensajes

    await update.message.chat.send_action("typing")
    try:
        async with httpx.AsyncClient(timeout=300) as cliente:
            r = await cliente.post(
                OLLAMA, json={"model": MODELO, "messages": historial, "stream": False}
            )
            r.raise_for_status()
    except httpx.HTTPError:
        historial.pop()
        await update.message.reply_text("No he podido hablar con Ollama.")
        return

    texto = r.json()["message"]["content"] or "(respuesta vacía)"
    historial.append({"role": "assistant", "content": texto})
    for i in range(0, len(texto), 4000):  # Telegram corta a los 4096
        await update.message.reply_text(texto[i : i + 4000])


app = Application.builder().token(os.environ["TELEGRAM_TOKEN"]).build()
app.add_handler(
    MessageHandler(
        filters.User(user_id=YO) & filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND,
        responder,
    )
)
app.run_polling()
```

Arráncalo con las dos variables puestas:

```bash
export TELEGRAM_TOKEN="el-token-de-botfather"
export TELEGRAM_USER_ID="123456789"
.venv/bin/python bot.py
```

## Las dos líneas que importan

La primera es el filtro `filters.User`. Un bot de Telegram lo puede encontrar cualquiera que sepa o adivine su nombre, y sin ese filtro cualquiera usaría tu GPU. Los mensajes de otros usuarios se ignoran sin contestar. Si quieres dar acceso a alguien, `user_id` admite una lista.

La segunda es el recorte del historial. El modelo no recuerda nada entre peticiones: la memoria es la lista de mensajes que le mandas cada vez. Si la dejas crecer, cada respuesta tarda más y al final lo antiguo se sale de la ventana de contexto. El historial vive en la memoria del proceso, así que al reiniciar se empieza de cero.

Para que siga funcionando cuando cierres la terminal, ejecútalo como servicio de systemd, con el token en un fichero de entorno que solo pueda leer el usuario del servicio.

Lo que no haría con este bot es darle herramientas para ejecutar comandos en tus máquinas. Que conteste preguntas es una cosa; que un modelo pequeño decida qué se ejecuta en un servidor, otra muy distinta.

El script no está probado contra Telegram ni contra un Ollama real.

## Para seguir

Para que conteste sobre tus propios documentos, mira el [RAG en local](rag_basics.md). Las integraciones con Slack y Discord están en la [página de chatbots de la documentación](https://docs.frikiteam.es/doc/ai/chatbots_locales/).
