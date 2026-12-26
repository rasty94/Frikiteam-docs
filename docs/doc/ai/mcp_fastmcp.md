---
title: "MCP (Model Context Protocol) y FastMCP"
description: "Qué es el Model Context Protocol (MCP) y cómo crear, probar y conectar un servidor con la biblioteca FastMCP"
keywords: "mcp, model context protocol, fastmcp, llm, api, devops"
tags: ['ai', 'llm', 'mcp', 'api']
updated: 2026-12-26
difficulty: intermediate
estimated_time: 6 min
category: Inteligencia Artificial
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de LLMs"
  - "Python básico"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# MCP (Model Context Protocol) y FastMCP

## Qué es MCP

El [Model Context Protocol](https://modelcontextprotocol.io/specification/latest) es un protocolo abierto, basado en mensajes JSON-RPC, para conectar aplicaciones que usan modelos con fuentes de datos y herramientas externas. La aplicación (host) abre un cliente por cada servidor MCP.

Un servidor puede ofrecer:

- **Herramientas** (tools): funciones que el modelo decide llamar.
- **Recursos** (resources): datos que se leen.
- **Prompts**: plantillas reutilizables.

El estándar define dos transportes: **stdio** (el cliente arranca el servidor como proceso local) y **Streamable HTTP** (servidor remoto, varios clientes).

MCP no es una API de inferencia: no sirve modelos, les da acceso a contexto y acciones.

## Qué es FastMCP

[FastMCP](https://gofastmcp.com/getting-started/welcome) es una biblioteca de Python para escribir servidores y clientes MCP sin implementar el protocolo a mano. Requiere Python 3.11 o posterior.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install fastmcp
```

## Servidor

Archivo `server.py`:

```python
from fastmcp import FastMCP

mcp = FastMCP("inventario")

SERVICIOS = {"web": "nginx en web1", "db": "postgresql en db1"}


@mcp.tool
def donde_corre(servicio: str) -> str:
    """Devuelve en qué máquina corre un servicio."""
    return SERVICIOS.get(servicio, "servicio desconocido")


@mcp.resource("inventario://servicios")
def servicios() -> dict:
    """Todos los servicios y su máquina."""
    return SERVICIOS


@mcp.prompt
def diagnostica(servicio: str) -> str:
    """Plantilla para diagnosticar un servicio."""
    return f"Diagnostica el servicio {servicio}. Consulta antes dónde corre."


if __name__ == "__main__":
    mcp.run()
```

El nombre, los parámetros y la descripción de cada herramienta salen de la función, sus anotaciones de tipo y su docstring.

## Probar en memoria

Archivo `prueba.py`, junto al servidor:

```python
import asyncio

from fastmcp import Client

from server import mcp


async def main():
    async with Client(mcp) as client:
        print([t.name for t in await client.list_tools()])
        result = await client.call_tool("donde_corre", {"servicio": "db"})
        print(result.data)


asyncio.run(main())
```

## Conectar un cliente local

Con Claude Code, desde la carpeta del proyecto (sin probar contra un cliente real; ver la [integración en la documentación](https://gofastmcp.com/docs/integrations/claude-code)):

```bash
claude mcp add inventario -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

## Transporte HTTP

Sustituye la llamada final por esta para servir en `http://127.0.0.1:8000/mcp`:

```python
mcp.run(transport="http", host="127.0.0.1", port=8000)
```

!!! warning "Antes de exponerlo"
    No escuches en otras interfaces sin [autenticación](https://gofastmcp.com/docs/servers/auth/authentication) y TLS: quien llegue al puerto puede llamar a las herramientas.

## Seguridad

- Empieza por herramientas de solo lectura y valida los argumentos.
- No expongas una herramienta que ejecute comandos arbitrarios.
- Mantén la confirmación del usuario en las que modifican algo: el modelo puede haber leído texto malicioso (prompt injection).

## Referencias

- [Model Context Protocol: especificación](https://modelcontextprotocol.io/specification/latest)
- [FastMCP: documentación](https://gofastmcp.com/getting-started/welcome)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [MCP TypeScript SDK](https://github.com/modelcontextprotocol/typescript-sdk)
- [Introducción a Large Language Models (LLMs)](llms_fundamentals.md)
