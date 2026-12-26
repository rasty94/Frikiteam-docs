---
title: "A Telegram bot that answers with your local model and listens only to you"
description: "A short script that joins Telegram and Ollama, with no open ports, conversation memory and filtering by user."
updated: 2026-12-26
---

You have a model running on the computer at home and you can only use it sitting in front of it. You'd like to ask it something from your phone without opening ports on the router or building a website.

A Telegram bot solves that. The script runs next to Ollama and it is the one that keeps asking Telegram whether there are new messages, so no connection comes in from outside.

It's worth knowing what still leaves your home. The model is local, but your questions and its answers go through Telegram's servers, and chats with bots are not end-to-end encrypted. For sensitive data, this is not the way.

## Before the script

You need [Ollama](ollama_basics.md) running with a model downloaded, for example `ollama pull llama3.2`. Then, in Telegram, open [@BotFather](https://core.telegram.org/bots/features#botfather), send `/newbot` and keep the token it gives you. Whoever has that token controls the bot.

You also need your user identifier. Send anything to your bot and ask for the [pending updates](https://core.telegram.org/bots/api#getupdates); your number is in `message.from.id`:

```bash
curl "https://api.telegram.org/bot$TELEGRAM_TOKEN/getUpdates"
```

## The bot

Install the [python-telegram-bot](https://python-telegram-bot.org/) library in a virtual environment:

```bash
python3 -m venv .venv
.venv/bin/pip install python-telegram-bot
```

And save this as `bot.py`:

```python
import os

import httpx  # ships with python-telegram-bot
from telegram import Update
from telegram.ext import Application, ContextTypes, MessageHandler, filters

OLLAMA = "http://localhost:11434/api/chat"
MODEL = "llama3.2"
ME = int(os.environ["TELEGRAM_USER_ID"])


async def reply(update: Update, context: ContextTypes.DEFAULT_TYPE):
    history = context.chat_data.setdefault("history", [])
    history.append({"role": "user", "content": update.message.text})
    del history[:-10]  # only the latest messages

    await update.message.chat.send_action("typing")
    try:
        async with httpx.AsyncClient(timeout=300) as client:
            r = await client.post(
                OLLAMA, json={"model": MODEL, "messages": history, "stream": False}
            )
            r.raise_for_status()
    except httpx.HTTPError:
        history.pop()
        await update.message.reply_text("I could not talk to Ollama.")
        return

    text = r.json()["message"]["content"] or "(empty answer)"
    history.append({"role": "assistant", "content": text})
    for i in range(0, len(text), 4000):  # Telegram cuts at 4096
        await update.message.reply_text(text[i : i + 4000])


app = Application.builder().token(os.environ["TELEGRAM_TOKEN"]).build()
app.add_handler(
    MessageHandler(
        filters.User(user_id=ME) & filters.ChatType.PRIVATE & filters.TEXT & ~filters.COMMAND,
        reply,
    )
)
app.run_polling()
```

Start it with both variables set:

```bash
export TELEGRAM_TOKEN="the-token-from-botfather"
export TELEGRAM_USER_ID="123456789"
.venv/bin/python bot.py
```

## The two lines that matter

The first is the `filters.User` filter. A Telegram bot can be found by anyone who knows or guesses its name, and without that filter anyone would use your GPU. Messages from other users are ignored without a reply. If you want to give someone access, `user_id` accepts a list.

The second is trimming the history. The model remembers nothing between requests: the memory is the list of messages you send it each time. If you let it grow, every answer takes longer and eventually the old part drops out of the context window. The history lives in the process memory, so a restart starts from scratch.

For it to keep working when you close the terminal, run it as a systemd service, with the token in an environment file that only the service user can read.

What I wouldn't do with this bot is give it tools to run commands on your machines. Answering questions is one thing; having a small model decide what gets executed on a server is a very different one.

The script has not been tested against Telegram or a real Ollama.

## Where to go next

To have it answer about your own documents, look at [local RAG](rag_basics.md). The Slack and Discord integrations are on the [chatbots page in the documentation](https://docs.frikiteam.es/en/doc/ai/chatbots_locales/).
