---
title: "Which vector database to choose: look at what you already have first"
description: "Chroma to try things out, pgvector if you already run PostgreSQL and Qdrant if you want a separate server, with a search example."
updated: 2026-12-26
---

You search your notes for "I ran out of space" and nothing shows up, because what you wrote back then was "disk full". A `LIKE` compares letters. What you want to compare is meaning.

The answer is to turn each text into an embedding, a list of numbers that a model computes so that similar texts end up close together. A vector database stores those lists and finds the ones nearest to your question's. There are many, and it is easy to spend more time comparing them than using one.

## To try things out, Chroma

[Chroma](https://github.com/chroma-core/chroma) installs with `pip` and keeps the index in a folder. There is no server to maintain. Install `chromadb` and `sentence-transformers` and save this as `search.py`:

```python
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction

embeddings = SentenceTransformerEmbeddingFunction(
    model_name="paraphrase-multilingual-MiniLM-L12-v2"
)
client = chromadb.PersistentClient(path="./index")
notes = client.get_or_create_collection("notes", embedding_function=embeddings)

notes.upsert(
    ids=["1", "2", "3"],
    documents=[
        "If the disk fills up, check the journald logs and rotate",
        "The website certificate is renewed with certbot",
        "To restart a stuck pod, delete the pod and let the Deployment recreate it",
    ],
    metadatas=[{"topic": "systems"}, {"topic": "web"}, {"topic": "kubernetes"}],
)

result = notes.query(query_texts=["I ran out of space"], n_results=2)
for text, distance in zip(result["documents"][0], result["distances"][0]):
    print(round(distance, 2), text)
```

The embedding model matters more than the database. If you give none, Chroma uses `all-MiniLM-L6-v2`, built for English; that is why a [multilingual one](https://huggingface.co/sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2) is requested here, so it also works if your notes are not in English. If you change models you have to reindex, because vectors from two models cannot be compared.

The Spanish version of the script works with Chroma 1.5.9 and the disk note comes first. Note that it always returns two results, relevant or not: the pod note shows up at almost the same distance. The search sorts by closeness and does not know when nothing is useful, so look at the distances with your own data before trusting it.

## If you already run PostgreSQL, pgvector

Before adding a new service, check whether the one you already back up and monitor is enough. [pgvector](https://github.com/pgvector/pgvector) is an extension that adds the `vector` type to PostgreSQL:

```sql
CREATE EXTENSION vector;
CREATE TABLE notes (id bigserial PRIMARY KEY, body text, topic text, embedding vector(384));
CREATE INDEX ON notes USING hnsw (embedding vector_cosine_ops);

SELECT body FROM notes
WHERE topic = 'systems'
ORDER BY embedding <=> $1
LIMIT 5;
```

The 384 is the size of the vectors from the model above, `<=>` is cosine distance and `$1` is the question's vector, which your program computes. The filter on `topic` is ordinary SQL, with your permissions and your backups. An index on the `vector` type accepts up to 2,000 dimensions. The SQL was checked against the documentation and has not been run.

The HNSW index is approximate: it answers fast at the cost of missing a neighbour now and then, and with a very selective `WHERE` it can return fewer rows than you ask for.

## When you want a separate server

If vector search is the heart of the application, or PostgreSQL is not in the picture, I would choose [Qdrant](https://github.com/qdrant/qdrant): one container, metadata filtering and a clear API.

```bash
docker run -p 127.0.0.1:6333:6333 -v "$PWD/qdrant:/qdrant/storage" qdrant/qdrant
```

The `127.0.0.1` is not decoration. Qdrant starts [without authentication](https://qdrant.tech/documentation/security/), and without that address anyone who can reach the machine can read and delete your collections.

[Milvus](https://milvus.io/) is designed to be spread across a cluster when one machine is not enough, with more parts to operate. [Weaviate](https://weaviate.io/) can compute the embeddings for you. [Pinecone](https://www.pinecone.io/) is a managed service: you run nothing and your data lives outside.

## Where to go next

Once search works, the next step is handing what it finds to a model: that is covered in [RAG, first steps](rag_basics.md). The [full comparison](https://docs.frikiteam.es/en/doc/ai/vector_databases/) includes indexes and licences.
