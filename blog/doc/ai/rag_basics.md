---
title: "Haz que tu modelo local conteste con tus runbooks: tu primer RAG"
description: "Un script corto con Ollama, Chroma y LangChain que busca en tus documentos antes de responder, sin sacar nada de tu red, y cómo saber si está fallando."
updated: 2026-12-26
---

Le preguntas a tu modelo local qué hacer cuando se llena el disco del servidor de backups y te contesta con seguridad y en general. No sabe que en tu caso hay un runbook que dice exactamente qué borrar y qué no tocar.

Entrenarlo con tu documentación sería caro y habría que repetirlo con cada cambio. Hay un camino más corto, que se llama RAG: antes de preguntar, buscas los trozos de tus documentos que tienen que ver con la pregunta y se los pegas al modelo como contexto.

## La idea en cuatro pasos

Partes los documentos en fragmentos. Un modelo de *embeddings* convierte cada fragmento en una lista de números que representa de qué habla. Esos números se guardan en una base vectorial. Cuando llega una pregunta, se convierte igual y se recuperan los fragmentos más cercanos.

El modelo de lenguaje solo aparece al final, para redactar la respuesta con lo que le has puesto delante.

## Montarlo

Necesitas [Ollama](ollama_basics.md) en marcha, Python y una carpeta `runbooks/` con ficheros Markdown.

```bash
ollama pull llama3.2
ollama pull bge-m3
pip install langchain-chroma langchain-ollama langchain-text-splitters
```

Para los embeddings elegiría [bge-m3](https://ollama.com/library/bge-m3) porque es multilingüe y tus notas probablemente mezclen español e inglés.

```python
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

docs = [
    Document(page_content=f.read_text(encoding="utf-8"), metadata={"fuente": str(f)})
    for f in Path("runbooks").rglob("*.md")
]
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
indice = Chroma.from_documents(
    splitter.split_documents(docs), OllamaEmbeddings(model="bge-m3")
)

pregunta = "¿Qué hago si se llena el disco de backups?"
trozos = indice.similarity_search(pregunta, k=4)
contexto = "\n\n".join(t.page_content for t in trozos)

respuesta = ChatOllama(model="llama3.2", temperature=0).invoke(
    "Responde solo con el contexto. Si no está, di que no lo sabes.\n\n"
    f"Contexto:\n{contexto}\n\nPregunta: {pregunta}"
)

print(respuesta.content)
print("Fuentes:", {t.metadata["fuente"] for t in trozos})
```

El índice vive en memoria y se reconstruye en cada ejecución. Con un puñado de runbooks es lo más cómodo, y te evita tener fragmentos antiguos o duplicados. Cuando tarde demasiado, pasa `persist_directory` a Chroma y piensa cómo vas a actualizarlo.

## Todo se queda en casa

Muchos ejemplos de RAG calculan los embeddings con un servicio externo, aunque el modelo que responde sea local. Eso manda tus documentos enteros fuera para indexarlos. Aquí las dos cosas pasan por Ollama.

El mismo cuidado vale si luego lo conviertes en un servicio. Ni Ollama ni la base vectorial deberían quedar publicados en la red sin autenticación. Y un índice con incidencias suele contener nombres de máquinas y algún secreto que alguien pegó donde no debía, así que decide quién puede preguntar.

## Cuando contesta mal

Imprime los trozos recuperados antes de culpar al modelo. Es lo primero y casi siempre lo más revelador.

Si el fragmento bueno no está entre ellos, el problema es de búsqueda. Puede que los trozos corten un procedimiento por la mitad, que `k` sea corto o que preguntes por un código de error exacto, que la búsqueda por significado maneja peor que la búsqueda por palabras. Para eso existe la búsqueda híbrida, que combina ambas.

Si el fragmento bueno sí está y la respuesta lo ignora o añade cosas, el problema es de generación. Prueba un modelo más capaz o aprieta la instrucción. Ninguna instrucción garantiza que no se invente algo, así que no le dejes ejecutar lo que propone sin leerlo.

Antes de afinar nada, apunta diez preguntas reales con el documento que debería salir en cada una. Después de cada cambio las vuelves a pasar y sabes si has mejorado o solo te lo parece.

No lo montaría todavía para tres ficheros: esos caben enteros en el contexto, o los abres tú. Empieza a merecer la pena cuando encontrar el runbook correcto ya cuesta.

El script usa la API actual de LangChain, pero no se ha probado de principio a fin con esos dos modelos, así que no hay salida de ejemplo que enseñarte.

## Para seguir

La [página de RAG en la documentación](https://docs.frikiteam.es/doc/ai/rag_basics/) tiene reranking, búsqueda híbrida y despliegue. Si la base vectorial se te queda pequeña, mira [bases de datos vectoriales](vector_databases.md).
