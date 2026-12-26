---
title: "Qué base de datos vectorial elegir: mira primero lo que ya tienes"
description: "Chroma para probar, pgvector si ya usas PostgreSQL y Qdrant si quieres un servidor aparte, con un ejemplo de búsqueda en español."
updated: 2026-12-26
---

Buscas en tus notas «me he quedado sin espacio» y no aparece nada, porque lo que escribiste entonces fue «disco lleno». Un `LIKE` compara letras. Lo que quieres comparar es el significado.

La solución es convertir cada texto en un embedding, una lista de números que un modelo calcula de forma que los textos parecidos queden cerca. Una base de datos vectorial guarda esas listas y encuentra las más próximas a la de tu pregunta. Hay muchas, y es fácil pasar más tiempo comparándolas que usando una.

## Para probar, Chroma

[Chroma](https://github.com/chroma-core/chroma) se instala con `pip` y guarda el índice en una carpeta. No hay servidor que mantener. Instala `chromadb` y `sentence-transformers` y guarda esto como `buscar.py`:

```python
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

embeddings = SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)
client = chromadb.PersistentClient(path="./indice")
notas = client.get_or_create_collection("notas", embedding_function=embeddings)

notas.upsert(
    ids=["1", "2", "3"],
    documents=[
        "Si el disco se llena, revisa los logs de journald y rota",
        "El certificado de la web se renueva con certbot",
        "Para reiniciar un pod atascado, borra el pod y deja que el Deployment lo recree",
    ],
    metadatas=[{"tema": "sistemas"}, {"tema": "web"}, {"tema": "kubernetes"}],
)

resultado = notas.query(query_texts=["me he quedado sin espacio"], n_results=2)
for texto, distancia in zip(resultado["documents"][0], resultado["distances"][0]):
    print(round(distancia, 2), texto)
```

El modelo de embeddings importa más que la base. Si no indicas ninguno, Chroma usa `all-MiniLM-L6-v2`, pensado para inglés; por eso aquí se pide uno [multilingüe](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2). Si cambias de modelo tienes que reindexar, porque los vectores de dos modelos no se pueden comparar.

El script funciona con Chroma 1.5.9 y la nota del disco sale la primera. Fíjate en que siempre devuelve dos resultados, vengan o no a cuento: la nota del pod aparece casi a la misma distancia. La búsqueda ordena por cercanía y no sabe cuándo nada sirve, así que mira las distancias con tus datos antes de fiarte.

## Si ya tienes PostgreSQL, pgvector

Antes de añadir un servicio nuevo, mira si te basta con el que ya copias y vigilas. [pgvector](https://github.com/pgvector/pgvector) es una extensión que añade el tipo `vector` a PostgreSQL:

```sql
CREATE EXTENSION vector;
CREATE TABLE notas (id bigserial PRIMARY KEY, texto text, tema text, embedding vector(384));
CREATE INDEX ON notas USING hnsw (embedding vector_cosine_ops);

SELECT texto FROM notas
WHERE tema = 'sistemas'
ORDER BY embedding <=> $1
LIMIT 5;
```

El 384 es el tamaño de los vectores del modelo de arriba, `<=>` es la distancia coseno y `$1` es el vector de la pregunta, que calcula tu programa. El filtro por `tema` es SQL de siempre, con tus permisos y tus copias de seguridad. Un índice sobre el tipo `vector` admite hasta 2.000 dimensiones. El SQL está contrastado con la documentación, sin ejecutar.

El índice HNSW es aproximado: responde rápido a cambio de saltarse algún vecino, y con un `WHERE` muy selectivo puede devolver menos filas de las que pides.

## Cuando quieres un servidor aparte

Si la búsqueda vectorial es el centro de la aplicación, o PostgreSQL no está en la foto, yo elegiría [Qdrant](https://github.com/qdrant/qdrant): un contenedor, filtrado por metadatos y una API clara.

```bash
docker run -p 127.0.0.1:6333:6333 -v "$PWD/qdrant:/qdrant/storage" qdrant/qdrant
```

El `127.0.0.1` no sobra. Qdrant arranca [sin autenticación](https://qdrant.tech/documentation/security/), y sin esa dirección cualquiera que llegue a la máquina puede leer y borrar tus colecciones.

[Milvus](https://milvus.io/) está pensado para repartirse en un clúster cuando una máquina no basta, con más piezas que operar. [Weaviate](https://weaviate.io/) puede calcular los embeddings por ti. [Pinecone](https://www.pinecone.io/) es un servicio gestionado: no administras nada y tus datos están fuera.

## Para seguir

Con la búsqueda funcionando, el siguiente paso es darle lo que encuentra a un modelo: está contado en [RAG, primeros pasos](rag_basics.md). La [comparativa completa](https://docs.frikiteam.es/doc/ai/vector_databases/) incluye índices y licencias.
