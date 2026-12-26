---
title: "A prompt a script can use: classifying tickets with a local model"
description: "From \"classify this\" to an answer in a fixed format: clear instructions, examples, a JSON schema and test cases with Ollama."
updated: 2026-12-26
---

You want a script to read every incoming ticket and send it to the right queue. You try "classify this: the application closes when I press send" in the chat and the answer is good. In the script, though, one day you get `Bug`, another day `It is a functional error.` and another a whole paragraph with apologies. Your `if` understands none of the three.

The problem is not that the model does not know what a failure is. It is that you have not told it what you expect back.

## Name the options and what to do when in doubt

A prompt for a machine is written like a specification: what to do, which values to choose from, what each one means and what happens when it is not clear.

```text
Classify a support ticket into one category:
- bug: something that worked or should work is failing
- feature: they ask for something that does not exist
- docs: the problem is in the documentation
- question: they ask how to do something
If two fit, pick the one that requires acting sooner.
```

The last line is the one most often forgotten. Without it, every doubtful case is settled by luck.

## Show a couple of cases

When the boundary between two categories is yours and not the dictionary's, two or three examples explain it better than another paragraph. This is called few-shot. Pick the cases that get confused, not the obvious ones: an "I cannot find how to export" that your team counts as a question, even if the user writes it as a complaint.

## Do not ask for the format, enforce it

"Answer only with JSON" helps, but it is still a request. Ollama accepts a [JSON schema in the `format` field](https://docs.ollama.com/capabilities/structured-outputs) and constrains the answer to that schema. Save this as `classify.py`:

```python
import json
import requests

SYSTEM = """Classify a support ticket into one category:
- bug: something that worked or should work is failing
- feature: they ask for something that does not exist
- docs: the problem is in the documentation
- question: they ask how to do something
If two fit, pick the one that requires acting sooner."""

SCHEMA = {
    "type": "object",
    "properties": {"category": {"enum": ["bug", "feature", "docs", "question"]}},
    "required": ["category"],
}


def classify(ticket: str) -> str:
    r = requests.post(
        "http://localhost:11434/api/chat",
        json={
            "model": "llama3.2",
            "messages": [
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": ticket},
            ],
            "format": SCHEMA,
            "options": {"temperature": 0},
            "stream": False,
        },
        timeout=120,
    )
    r.raise_for_status()
    return json.loads(r.json()["message"]["content"])["category"]


CASES = [
    ("The application closes when I press send", "bug"),
    ("It would be nice to export to CSV", "feature"),
    ("The example in the installation guide fails", "docs"),
    ("How do I change my password?", "question"),
]

for ticket, expected in CASES:
    got = classify(ticket)
    print("ok " if got == expected else "BAD", got, "|", ticket)
```

A `temperature` of 0 makes the model pick the most likely option almost every time, which is what you want for classification. It goes inside `options`; placed loose in the request, [the API](https://github.com/ollama/ollama/blob/main/docs/api.md) does not use it.

The schema guarantees the shape, not the correctness. A perfectly formed `feature` can be a bug.

## Measure before you tweak

The four lines in `CASES` are the most useful part of the file. Without them, you change one sentence of the prompt, try the ticket that was failing, see it now works and never find out you broke two others.

Grow them with real tickets, stripped of personal data, and add every failure that shows up. When you change models, run them again: a prompt tuned for one need not perform the same on another.

If it still fails on the same thing after clear examples, try a larger model before writing a prompt two screens long. And the ticket text is written by a stranger: it may carry instructions inside. With the schema the worst it can achieve is a wrong category, so do not wire that category to anything destructive.

The script has not been tested against a running Ollama; the calls were checked against the documentation.

## Where to go next

The [prompt engineering page](https://docs.frikiteam.es/en/doc/ai/prompt_engineering/) covers chain-of-thought, roles and prompt chaining. If you do not have a local model yet, start with [Ollama](ollama_basics.md).
