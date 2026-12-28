---
title: "n8n: user onboarding and a Telegram bot without writing code"
description: "Two n8n workflows explained step by step, what they lack before you rely on them, and how to run n8n on your own server with Docker."
updated: 2026-12-28
---

Someone new joins the company. HR opens a ticket and support creates the email account, then the Jira one, then the Slack one, copying the same details three times. I have worked in support, and anything you can speed up there makes a world of difference.

That's what [n8n](https://n8n.io/) is for: you draw the steps in the browser, connect them and it runs them. Each box is a node that knows how to talk to a service, so there are no integrations to code.

## User onboarding

![n8n onboarding workflow: initial form, Google Workspace account creation, a branch on whether the person is a manager for Jira, and Slack sign-up](n8n-alta-usuarios.png)

Read it from left to right. HR fills in a form published by n8n itself, and submitting it creates the Google Workspace account. From there it splits in two. One branch checks whether the person is a manager and adds them to Jira as an administrator or as a member. The other creates the Slack user and completes their profile.

No tickets and nothing to copy. To use it for real I would add two things that aren't in the drawing.

**A door on the form.** Whoever reaches that address can create accounts and, with one checkbox, Jira administrators. The form node can [ask for a username and password](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.formtrigger): turn it on, even if only HR knows the address.

**A warning when it stops halfway.** If Slack fails, the Google account already exists and nobody finds out until the person asks. In n8n you solve this with another workflow that starts with [Error Trigger](https://docs.n8n.io/integrations/builtin/core-nodes/n8n-nodes-base.errortrigger) and sends a message. You then select it as the error workflow in the first one's settings. It only fires on automatic runs, so you won't see it act while you test by hand.

## The Telegram bot

![n8n workflow with Telegram and AI: command pre-processing, branch selection for chat or image generation with GPT/DALL-E, and sending the reply](n8n-telegram-ia.png)

This second workflow starts with a Telegram message. It prepares the text, shows the "typing…" status and checks which command came in. On `/start`, it says hello. On `/image`, it asks a model for a picture and sends it. With no command, it chats. And if it doesn't recognise the request, it answers with an error instead of staying silent.

That last branch is the one people tend to forget. A bot that doesn't reply looks broken, even when it's working.

There are two details to settle before publishing it. Telegram only delivers messages to an [HTTPS address](https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.telegramtrigger/common-issues), so your n8n has to be reachable from the internet with a certificate. And anyone who finds the bot can use it: if there's a paid model behind it, the bill is yours. The trigger has a [Restrict User IDs](https://docs.n8n.io/integrations/builtin/trigger-nodes/n8n-nodes-base.telegramtrigger) option so it only serves the people you choose.

## Running it on your server

The Community Edition is free and you can host it at home. This `compose.yml` is enough to try it:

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

Open it at `http://localhost:5678` and create the admin account. As it stands, it can only be reached from the machine itself, which is the sensible way to start. I ran it with n8n 3.7.6.

Everything is in that volume: the workflows, the credentials and the key that encrypts them. Back it up whole, because with the database and no key you would have to type every password again.

The [official Docker Compose guide](https://docs.n8n.io/deploy/host-n8n/install-options/install-using-docker-compose) sets up quite a bit more, because it includes the AI assistant. One of its pieces runs privileged on the host, and the guide itself asks for a dedicated machine. If you only want workflows like these, you don't need it. On Proxmox VE there's also the [community script](https://community-scripts.org/scripts/n8n), and if you'd rather not maintain it yourself, there are [managed plans](https://n8n.io/pricing/).

## Which one to start with

One you do by hand today, that comes up every week and breaks nothing if it goes wrong. A Telegram notification will do. User onboarding is better left for when you know what happens when a workflow fails.

## Where to go next

If you want the bot with a model running on your own machine, with no bill, there's [a Telegram bot that answers with your local model](../ai/chatbots_locales.md). The [n8n page in the documentation](https://docs.frikiteam.es/en/doc/automation/n8n/) sums up both workflows.
