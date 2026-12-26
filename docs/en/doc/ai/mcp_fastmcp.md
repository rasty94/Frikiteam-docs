---
title: "MCP (Model Context Protocol) and FastMCP"
description: "What the Model Context Protocol (MCP) is and how to create, test and connect a server with the FastMCP library"
keywords: "mcp, model context protocol, fastmcp, llm, api, devops"
tags: ["ai", "llm", "mcp", "api"]
updated: 2026-12-26
difficulty: intermediate
estimated_time: 6 min
category: Artificial Intelligence
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Basic understanding of LLMs"
  - "Basic Python"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# MCP (Model Context Protocol) and FastMCP

## What MCP is

The [Model Context Protocol](https://modelcontextprotocol.io/specification/latest) is an open protocol, based on JSON-RPC messages, for connecting applications that use models to external data sources and tools. The application (host) opens one client per MCP server.

A server can offer:

- **Tools**: functions the model decides to call.
- **Resources**: data to be read.
- **Prompts**: reusable templates.

The standard defines two transports: **stdio** (the client starts the server as a local process) and **Streamable HTTP** (remote server, several clients).

MCP is not an inference API: it does not serve models, it gives them access to context and actions.

## What FastMCP is

[FastMCP](https://gofastmcp.com/getting-started/welcome) is a Python library for writing MCP servers and clients without implementing the protocol by hand. It requires Python 3.11 or later.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install fastmcp
```

## Server

File `server.py`:

```python
from fastmcp import FastMCP

mcp = FastMCP("inventory")

SERVICES = {"web": "nginx on web1", "db": "postgresql on db1"}


@mcp.tool
def where_runs(service: str) -> str:
    """Return which machine a service runs on."""
    return SERVICES.get(service, "unknown service")


@mcp.resource("inventory://services")
def services() -> dict:
    """All services and their machines."""
    return SERVICES


@mcp.prompt
def diagnose(service: str) -> str:
    """Template to diagnose a service."""
    return f"Diagnose the service {service}. First look up where it runs."


if __name__ == "__main__":
    mcp.run()
```

The name, parameters and description of each tool come from the function, its type annotations and its docstring.

## Test in memory

File `check.py`, next to the server:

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

## Connect a local client

With Claude Code, from the project folder (untested against a real client; see the [integration docs](https://gofastmcp.com/docs/integrations/claude-code)):

```bash
claude mcp add inventory -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

## HTTP transport

Replace the final call with this one to serve on `http://127.0.0.1:8000/mcp`:

```python
mcp.run(transport="http", host="127.0.0.1", port=8000)
```

!!! warning "Before exposing it"
    Do not listen on other interfaces without [authentication](https://gofastmcp.com/docs/servers/auth/authentication) and TLS: whoever reaches the port can call the tools.

## Security

- Start with read-only tools and validate the arguments.
- Do not expose a tool that runs arbitrary commands.
- Keep user confirmation on the ones that change something: the model may have read malicious text (prompt injection).

## References

- [Model Context Protocol: specification](https://modelcontextprotocol.io/specification/latest)
- [FastMCP: documentation](https://gofastmcp.com/getting-started/welcome)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [MCP TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk)
- [Introduction to Large Language Models (LLMs)](llms_fundamentals.md)
