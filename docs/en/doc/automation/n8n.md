---
title: "n8n: user onboarding and a Telegram bot without writing code"
description: "Automating without code using n8n: a real onboarding workflow that creates the account in Google Workspace, Jira and Slack according to the role."
tags: ['automation', 'devops']
updated: 2026-12-28
difficulty: beginner
estimated_time: 3 min
category: DevOps
status: published
last_reviewed: 2026-12-26
prerequisites: ["None"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# n8n: user onboarding and a Telegram bot without writing code

## Automating without getting stuck on the first step

These days we all end up trying to automate as much as possible, and we often get stuck because it is a complex task with a long learning curve.

n8n (along with other tools we will cover another day) solves exactly that: it simplifies the process and lets you draw the automations you want to build.

## Practical example: onboarding users in Google Workspace, Jira and Slack

![n8n onboarding workflow: initial form, account creation in Google Workspace, a branch in Jira depending on whether the user is a manager, and the Slack account](n8n-alta-usuarios.png)

This is a very simple workflow, but a very useful one day to day:

1. It collects the data from an onboarding form.
2. It creates the user in Google Workspace.
3. It creates the user in Jira according to their role:
    - Manager → Admin.
    - Not a manager → Member.
4. It creates the user in Slack and fills in their profile with the right values.

Simple, isn't it? In a support team, this small workflow speeds things up enormously: give HR a form and they can onboard new employees without repetitive tickets. I have worked in support, and anything you can speed up makes a world of difference.

## One step further: AI workflows from Telegram

![n8n workflow with Telegram and AI: command preprocessing, branch selection for chat or image generation with GPT/DALL-E, and the reply](n8n-telegram-ia.png)

This second workflow is driven from Telegram. It routes each operation to one model or another depending on the command received in the chat (conversation, welcome or image generation), and it handles unsupported commands as errors.

## Trying it on your own server

The best part is that you can host it on your own infrastructure with the Community Edition, which is free. There are two ways: the official Docker deployment or, if you use Proxmox VE, the community script. If you would rather not maintain it yourself, n8n also offers managed plans.

In future articles we will look at examples for common day-to-day cases.

I hope you found it interesting!

## References

- [Official n8n deployment with Docker Compose](https://docs.n8n.io/deploy/host-n8n/install-options/install-using-docker-compose)
- [n8n plans and licence](https://n8n.io/pricing/)
- [n8n script for Proxmox VE (Community Scripts)](https://community-scripts.org/scripts/n8n)
