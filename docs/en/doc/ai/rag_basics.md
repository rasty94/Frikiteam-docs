---
title: "RAG - Retrieval-Augmented Generation"
description: "How RAG (Retrieval-Augmented Generation) works: embeddings, vector search, chunking and practical integration with local LLMs."
updated: 2027-01-01
last_reviewed: 2026-12-26
tags: ['ai', 'rag', 'llm', 'vector-db']
difficulty: intermediate
category: Artificial Intelligence
status: published
estimated_time: 17 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Basic Python"
---


# RAG: Retrieval-Augmented Generation

## The problem

A local LLM handles general knowledge well, yet knows nothing about your internal runbooks, yesterday's incidents or company docs — and fine-tuning it every week is impractical. **RAG (Retrieval-Augmented Generation)** closes that gap by retrieving the relevant passages from your own knowledge base first and injecting them as context before generating an answer.

## RAG Architecture

```mermaid
graph LR
    A[User] --> B[Query]
    B --> C[Embedding Model]
    C --> D[Vector DB Search]
    D --> E[Relevant Documents]
    E --> F[LLM + Context]
    F --> G[Response]
```

### Main Components

1. **Embedding Model**: Converts text into numerical vectors (embeddings)
2. **Vector Database**: Stores and searches documents by semantic similarity
3. **Retriever**: Searches for relevant documents based on the query
4. **LLM**: Generates response using retrieved context

## Use Cases in DevOps

!!! warning "Version dependent"
    The examples use LangChain 1.x: the `langchain-community`, `langchain-chroma`, `langchain-ollama` and `langchain-text-splitters` packages replace the old `langchain.*` imports, and the classic chains (`RetrievalQA`) live in `langchain-classic`. Check the imports against your installed version.

### 1. Internal Knowledge Base
```python
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_ollama import OllamaLLM
from langchain_classic.chains import RetrievalQA

# Initialize embedding model
# Local: with an external service your internal documents leave your network
embeddings = OllamaEmbeddings(model="bge-m3")

# Load documents into vector DB
vectorstore = Chroma.from_documents(
    documents=docs,
    embedding=embeddings,
    persist_directory="./chroma_db"
)

# Create RAG chain
llm = OllamaLLM(model="llama3.2")
qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    retriever=vectorstore.as_retriever()
)

# Query
response = qa_chain.invoke({"query": "How to configure Prometheus in Kubernetes?"})
```

### 2. Log Analysis
```python
from langchain_community.document_loaders import DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Load logs
loader = DirectoryLoader('/var/log/', glob='**/*.log')
documents = loader.load()

# Split into chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)
chunks = text_splitter.split_documents(documents)

# Create RAG for analysis
vectorstore = Chroma.from_documents(chunks, embeddings)
```

### 3. Assisted Technical Documentation
```python
# Load project documentation
from langchain_community.document_loaders import UnstructuredMarkdownLoader

from pathlib import Path

docs = []
for md_file in [Path("README.md"), Path("CONTRIBUTING.md"), *Path("docs").rglob("*.md")]:
    loader = UnstructuredMarkdownLoader(str(md_file))
    docs.extend(loader.load())

# RAG to answer about the project
qa = RetrievalQA.from_chain_type(
    llm=OllamaLLM(model="mistral"),
    retriever=Chroma.from_documents(docs, embeddings).as_retriever()
)
```

## Frameworks and Tools

### LangChain
Most popular framework for RAG with Python.

**Advantages:**
- Wide integration with LLMs and vector DBs
- Modular components (chains, agents)
- Large community and documentation

**Installation:**
```bash
pip install langchain langchain-classic langchain-community langchain-chroma langchain-ollama langchain-openai langchain-text-splitters chromadb unstructured markdown rank_bm25
```

### LlamaIndex
Specialized in document indexing and querying.

**Advantages:**
- Optimized for large data volumes
- Efficient indexing
- Support for multiple backends

**Installation:**
```bash
pip install llama-index
```

### Haystack
Search and RAG framework by Deepset.

**Advantages:**
- Flexible pipelines
- Elasticsearch integration
- Semantic search support

## RAG Optimization

### 1. Chunking Strategy
```python
# Recursive strategy with overlap
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200,
    separators=["\n\n", "\n", " ", ""]
)
```

### 2. Reranking
```python
from langchain_classic.retrievers import ContextualCompressionRetriever
from langchain_classic.retrievers.document_compressors import LLMListwiseRerank
from langchain_ollama import ChatOllama

# Use LLM to reorder results
compressor = LLMListwiseRerank.from_llm(ChatOllama(model="llama3.2"), top_n=3)
compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=vectorstore.as_retriever()
)
```

### 3. Hybrid Search
```python
# Combine semantic search with keyword search
from langchain_community.retrievers import BM25Retriever  # requiere rank_bm25
from langchain_classic.retrievers import EnsembleRetriever

bm25_retriever = BM25Retriever.from_documents(docs)
ensemble_retriever = EnsembleRetriever(
    retrievers=[bm25_retriever, vectorstore.as_retriever()],
    weights=[0.3, 0.7]
)
```

## Evaluation Metrics

### 1. Answer quality
```python
from langchain_classic.evaluation import QAEvalChain

# Compare generated answers against the expected ones
eval_chain = QAEvalChain.from_llm(llm)
results = eval_chain.evaluate(
    examples=test_cases,
    predictions=predictions
)
```

### 2. Latency
```python
import time

start = time.time()
response = qa_chain.invoke({"query": query})
latency = time.time() - start
print(f"Latency: {latency:.2f}s")
```

### 3. Costs
```python
# Only counts calls to OpenAI models; with Ollama it returns zero
from langchain_community.callbacks import get_openai_callback

with get_openai_callback() as cb:
    response = qa_chain.invoke({"query": query})
    print(f"Tokens: {cb.total_tokens}")
    print(f"Cost: ${cb.total_cost}")
```

## Production Architecture

### Docker Compose
```yaml
services:
  rag-api:
    image: rag-service:latest
    ports:
      - "127.0.0.1:8000:8000"  # local only: the API has no authentication
    environment:
      - OLLAMA_HOST=ollama:11434
      - CHROMA_HOST=chromadb:8000
    depends_on:
      - ollama
      - chromadb

  ollama:
    image: ollama/ollama:latest
    ports:
      - "127.0.0.1:11434:11434"  # no authentication: do not expose it
    volumes:
      - ollama_data:/root/.ollama

  chromadb:
    image: chromadb/chroma:latest
    ports:
      - "127.0.0.1:8001:8000"
    volumes:
      - chroma_data:/data

volumes:
  ollama_data:
  chroma_data:
```

### Kubernetes Deployment
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: rag-service
spec:
  replicas: 3
  selector:
    matchLabels:
      app: rag-service
  template:
    metadata:
      labels:
        app: rag-service
    spec:
      containers:
      - name: rag
        image: rag-service:latest
        ports:
        - containerPort: 8000
        env:
        - name: OLLAMA_HOST
          value: "ollama-service:11434"
        - name: CHROMA_HOST
          value: "chroma-service:8000"
        resources:
          requests:
            memory: "2Gi"
            cpu: "1000m"
          limits:
            memory: "4Gi"
            cpu: "2000m"
```

## Best Practices

### 1. Security
- **Input sanitization**: Validate user queries
- **Access control**: Implement authentication for RAG API
- **Encryption**: Protect sensitive data in vector DB

### 2. Performance
- **Embedding cache**: Avoid recalculating repeated embeddings
- **Batch processing**: Process documents in batches
- **Incremental indexing**: Update only new/modified documents

### 3. Monitoring
```python
from prometheus_client import Counter, Histogram

rag_queries = Counter('rag_queries_total', 'Total RAG queries')
rag_latency = Histogram('rag_query_duration_seconds', 'RAG query duration')

@rag_latency.time()
def query_rag(question):
    rag_queries.inc()
    return qa_chain.invoke({"query": question})
```

## Troubleshooting

### Issue: Irrelevant responses
**Solution:**
- Adjust chunk size
- Improve embedding quality
- Use reranking

### Issue: High latency
**Solution:**
- Implement cache
- Reduce number of retrieved documents
- Use approximate indexes (ANN)

### Issue: High costs
**Solution:**
- Use local models (Ollama)
- Implement response cache
- Optimize number of tokens in context

## References

- [LangChain Documentation](https://docs.langchain.com/oss/python/langchain/quickstart)
- [LlamaIndex](https://developers.llamaindex.ai/python/framework/)
- [RAG Paper - Lewis et al.](https://arxiv.org/abs/2005.11401)
- [Chroma DB](https://www.trychroma.com/)
- [Ollama: llama3.2](https://ollama.com/library/llama3.2)
- [Automated Technical Content Generation with LLMs](contenido_tecnico.md)

## Next Steps

- [Vector Databases](vector_databases.md) - Deep dive into vector databases
- [Ollama Basics](ollama_basics.md) - Local LLM models
- [Model Evaluation](model_evaluation.md) - Performance evaluation
