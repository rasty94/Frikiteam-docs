---
title: "Tu primer servidor MCP: una función de Python que el asistente puede llamar"
description: "Qué es el Model Context Protocol y cómo exponer una herramienta propia con FastMCP, probarla y conectarla a Claude Code."
updated: 2026-12-26
---

Preguntas a tu asistente en qué máquina corre la base de datos y se lo inventa, o te dice que no puede saberlo. Tú tienes el dato en un fichero, un inventario o una API. Falta una forma de que lo consulte sin que se lo pegues cada vez.

Para eso está el [Model Context Protocol](https://modelcontextprotocol.io/specification/latest), MCP. Define cómo una aplicación con un modelo habla con programas que le ofrecen cosas, con mensajes JSON-RPC. Tu programa es el servidor y la aplicación es el cliente. Escribes la herramienta una vez y sirve en cualquier cliente que hable el protocolo.

Un servidor puede ofrecer herramientas (funciones que el modelo decide llamar), recursos (datos que se leen) y prompts (plantillas). Aquí basta con una herramienta.

## La herramienta

[FastMCP](https://gofastmcp.com/getting-started/welcome) es una biblioteca de Python que se ocupa del protocolo. Necesitas Python 3.11 o posterior:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install fastmcp
```

Guarda esto como `server.py`:

```python
from fastmcp import FastMCP

mcp = FastMCP("inventario")

SERVICIOS = {"web": "nginx en web1", "db": "postgresql en db1"}


@mcp.tool
def donde_corre(servicio: str) -> str:
    """Devuelve en qué máquina corre un servicio."""
    return SERVICIOS.get(servicio, "servicio desconocido")


if __name__ == "__main__":
    mcp.run()
```

No hay nada de protocolo a la vista. FastMCP saca el nombre de la herramienta de la función, los parámetros de las anotaciones de tipo y la descripción del docstring. Esa descripción es lo que lee el modelo para decidir si la llama, así que escríbela para él: qué hace y cuándo sirve.

## Pruébalo sin modelo

Antes de conectarlo a nada, llámalo tú. El cliente de FastMCP puede hablar con el servidor en memoria, sin procesos ni puertos. Guarda `prueba.py` al lado:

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

`python prueba.py` imprime la lista con `donde_corre` y después `postgresql en db1`. Si algo falla aquí, el problema es tu código y no el asistente. Esa prueba, con estos dos ficheros, funciona en FastMCP 4.2.11.

## Conéctalo

Con `mcp.run()` sin argumentos, el servidor habla por la entrada y salida estándar: el cliente lo arranca como un proceso hijo. En Claude Code se registra así, desde la carpeta del proyecto:

```bash
claude mcp add inventario -- "$PWD/.venv/bin/python" "$PWD/server.py"
```

Las rutas van completas porque el cliente no hereda tu entorno virtual activado. Después pregunta dónde corre la base de datos y debería pedirte permiso para usar la herramienta. La conexión con un cliente real queda sin probar; el comando sigue la [documentación de FastMCP](https://gofastmcp.com/docs/integrations/claude-code). Otros clientes piden lo mismo con su propio fichero de configuración.

Existe también el transporte HTTP, para que varios clientes usen un servidor remoto. No lo abras a la red sin [autenticación](https://gofastmcp.com/docs/servers/auth/authentication) y TLS: quien llegue al puerto puede llamar a tus herramientas.

## Lo que puede salir mal

Una herramienta es código tuyo que se ejecuta porque un modelo lo ha pedido, y el modelo puede haber leído un texto malicioso que le empuje a pedirlo. Empieza por herramientas que solo lean. No escribas una que ejecute el comando que le pasen. Valida los argumentos como los validarías si vinieran de un formulario público, y no quites la confirmación del cliente para las que modifican algo.

## Para seguir

La [página de MCP y FastMCP](https://docs.frikiteam.es/doc/ai/mcp_fastmcp/) añade recursos, prompts y el transporte HTTP. Si el dato que te falta está en documentos y no en una función, mira [RAG](rag_basics.md).
