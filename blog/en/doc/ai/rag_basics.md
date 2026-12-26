---
title: "Make your local model answer from your runbooks: your first RAG"
description: "A short script with Ollama, Chroma and LangChain that searches your documents before answering, keeps everything on your network, and how to tell when it fails."
updated: 2026-12-26
---

You ask your local model what to do when the backup server's disk fills up and it answers confidently and in general terms. It does not know that in your case there is a runbook saying exactly what to delete and what to leave alone.

Training it on your documentation would be expensive and you would have to repeat it with every change. There is a shorter road, called RAG: before asking, you find the pieces of your documents related to the question and paste them to the model as context.

## The idea in four steps

You split the documents into chunks. An *embeddings* model turns each chunk into a list of numbers that represents what it is about. Those numbers are stored in a vector database. When a question arrives, it is converted the same way and the closest chunks are retrieved.

The language model only shows up at the end, to write the answer from what you have put in front of it.

## Building it

You need [Ollama](ollama_basics.md) running, Python and a `runbooks/` folder with Markdown files.

```bash
ollama pull llama3.2
ollama pull bge-m3
pip install langchain-chroma langchain-ollama langchain-text-splitters
```

For embeddings I would pick [bge-m3](https://ollama.com/library/bge-m3) because it is multilingual and your notes probably mix languages.

```python
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_ollama import ChatOllama, OllamaEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

docs = [
    Document(page_content=f.read_text(encoding="utf-8"), metadata={"source": str(f)})
    for f in Path("runbooks").rglob("*.md")
]
splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
index = Chroma.from_documents(
    splitter.split_documents(docs), OllamaEmbeddings(model="bge-m3")
)

question = "What do I do if the backup disk fills up?"
chunks = index.similarity_search(question, k=4)
context = "\n\n".join(c.page_content for c in chunks)

answer = ChatOllama(model="llama3.2", temperature=0).invoke(
    "Answer only from the context. If it is not there, say you do not know.\n\n"
    f"Context:\n{context}\n\nQuestion: {question}"
)

print(answer.content)
print("Sources:", {c.metadata["source"] for c in chunks})
```

The index lives in memory and is rebuilt on every run. With a handful of runbooks that is the most convenient, and it spares you stale or duplicated chunks. When it takes too long, pass `persist_directory` to Chroma and think about how you will keep it up to date.

## Everything stays at home

Many RAG examples compute the embeddings with an external service, even when the model that answers is local. That sends your whole documents outside to index them. Here both go through Ollama.

The same care applies if you later turn it into a service. Neither Ollama nor the vector database should be exposed on the network without authentication. And an index of incidents usually holds machine names and the odd secret someone pasted where they should not, so decide who gets to ask.

## When it answers badly

Print the retrieved chunks before blaming the model. It is the first thing to do and nearly always the most revealing.

If the right chunk is not among them, the problem is retrieval. The chunks may be cutting a procedure in half, `k` may be too small, or you may be asking for an exact error code, which search by meaning handles worse than search by words. That is what hybrid search is for, combining both.

If the right chunk is there and the answer ignores it or adds things, the problem is generation. Try a more capable model or tighten the instruction. No instruction guarantees it will not make something up, so do not let it run what it proposes without reading it.

Before tuning anything, write down ten real questions with the document that should come up for each. After every change you run them again and know whether you improved or it only looks that way.

I would not build this for three files yet: those fit whole in the context, or you just open them. It starts to pay off when finding the right runbook is already hard.

The script uses LangChain's current API, but it has not been tried end to end with those two models, so there is no sample output to show you.

## Where to go next

The [RAG page in the documentation](https://docs.frikiteam.es/en/doc/ai/rag_basics/) has reranking, hybrid search and deployment. If the vector store gets too small for you, see [vector databases](vector_databases.md).
