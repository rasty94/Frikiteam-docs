---
title: "Your first MCP server: a Python function your assistant can call"
description: "What the Model Context Protocol is and how to expose a tool of your own with FastMCP, test it and connect it to Claude Code."
updated: 2026-12-26
---

You ask your assistant which machine runs the database and it makes something up, or says it cannot know. You have that information in a file, an inventory or an API. What is missing is a way for it to look it up without you pasting it every time.

That is what the [Model Context Protocol](https://modelcontextprotocol.io/specification/latest), MCP, is for. It defines how an application with a model talks to programs that offer it things, using JSON-RPC messages. Your program is the server and the application is the client. You write the tool once and it works in any client that speaks the protocol.

A server can offer tools (functions the model decides to call), resources (data to be read) and prompts (templates). One tool is enough here.

## The tool

[FastMCP](https://gofastmcp.com/getting-started/welcome) is a Python library that takes care of the protocol. You need Python 3.11 or later:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install fastmcp
```

Save this as `server.py`:

```python
from fastmcp import FastMCP

mcp = FastMCP("inventory")

SERVICES = {"web": "nginx on web1", "db": "postgresql on db1"}


@mcp.tool
def where_runs(service: str) -> str:
    """Return which machine a service runs on."""
    return SERVICES.get(service, "unknown service")


if __name__ == "__main__":
    mcp.run()
```

There is no protocol in sight. FastMCP takes the tool name from the function, the parameters from the type annotations and the description from the docstring. That description is what the model reads to decide whether to call it, so write it for the model: what it does and when it helps.

## Test it without a model

Before connecting it to anything, call it yourself. FastMCP's client can talk to the server in memory, with no processes or ports. Save `check.py` next to it:

```python
import asyncio

from fastmcp import Client

from server import mcp


async def main():
    async with Client(mcp) as client:
        print([t.name for t in await client.list_tools()])
        result = await client.call_tool("where_runs", {"service": "db"})
        print(result.data)


asyncio.run(main())
```

`python check.py` prints the list with `where_runs` and then `postgresql on db1`. If something fails here, the problem is your code and not the assistant. This test, with these two files, works on FastMCP 4.2.11.

## Connect it

With `mcp.run()` and no arguments, the server talks over standard input and output: the client starts it as a child process. In Claude Code you register it like this, from the project folder:

```bash
claude mcp add inventory -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

The paths are absolute because the client does not inherit your activated virtual environment. Then ask where the database runs and it should ask your permission to use the tool. The connection with a real client is untested; the command follows the [FastMCP documentation](https://gofastmcp.com/docs/integrations/claude-code). Other clients ask for the same thing in their own configuration file.

There is also an HTTP transport, so that several clients can use a remote server. Do not open it to the network without [authentication](https://gofastmcp.com/docs/servers/auth/authentication) and TLS: whoever reaches the port can call your tools.

## What can go wrong

A tool is your code running because a model asked for it, and the model may have read a malicious text that pushes it to ask. Start with read-only tools. Do not write one that runs whatever command it is given. Validate the arguments as you would if they came from a public form, and do not remove the client's confirmation for the ones that change something.

## Where to go next

The [MCP and FastMCP page](https://docs.frikiteam.es/en/doc/ai/mcp_fastmcp/) adds resources, prompts and the HTTP transport. If the information you are missing lives in documents rather than in a function, look at [RAG](rag_basics.md).
