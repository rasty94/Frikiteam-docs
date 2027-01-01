---
title: "RAG - Retrieval-Augmented Generation"
description: "Cómo funciona RAG (Retrieval-Augmented Generation): embeddings, búsqueda vectorial, chunking e integración práctica con LLMs locales."
updated: 2027-01-01
tags: ['ai', 'rag', 'llm', 'vector-db']
difficulty: intermediate
estimated_time: 17 min
category: Inteligencia Artificial
status: published
last_reviewed: 2026-12-26
prerequisites:
  - "Conocimientos básicos de DevOps"
  - "Python básico"
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# RAG: Retrieval-Augmented Generation

## El problema

Un LLM local responde bien sobre conocimiento general, pero no sabe nada de tus runbooks internos, tus incidencias de ayer ni la documentación propia de tu empresa —y reentrenarlo cada semana no es viable. **RAG (Retrieval-Augmented Generation)** resuelve ese hueco buscando primero los fragmentos relevantes en tu base documental e inyectándolos como contexto antes de generar la respuesta.

## Arquitectura de RAG

```mermaid
graph LR
    A[Usuario] --> B[Query]
    B --> C[Embedding Model]
    C --> D[Vector DB Search]
    D --> E[Documentos Relevantes]
    E --> F[LLM + Context]
    F --> G[Respuesta]
```

### Componentes Principales

1. **Embedding Model**: Convierte texto en vectores numéricos (embeddings)
2. **Vector Database**: Almacena y busca documentos por similitud semántica
3. **Retriever**: Busca documentos relevantes basándose en la consulta
4. **LLM**: Genera respuesta usando contexto recuperado

## Casos de Uso en DevOps

!!! warning "Depende de la versión"
    Los ejemplos usan LangChain 1.x: los paquetes `langchain-community`, `langchain-chroma`, `langchain-ollama` y `langchain-text-splitters` sustituyen a los antiguos imports de `langchain.*`, y las cadenas clásicas (`RetrievalQA`) viven en `langchain-classic`. Comprueba los imports en tu versión instalada.

### 1. Knowledge Base Interna
```python
from langchain_ollama import OllamaEmbeddings
from langchain_chroma import Chroma
from langchain_ollama import OllamaLLM
from langchain_classic.chains import RetrievalQA

# Inicializar embedding model
# En local: con un servicio externo, tus documentos internos salen de tu red
embeddings = OllamaEmbeddings(model="bge-m3")

# Cargar documentos en vector DB
vectorstore = Chroma.from_documents(
    documents=docs,
    embedding=embeddings,
    persist_directory="./chroma_db"
)

# Crear chain RAG
llm = OllamaLLM(model="llama3.2")
qa_chain = RetrievalQA.from_chain_type(
    llm=llm,
    retriever=vectorstore.as_retriever()
)

# Consultar
response = qa_chain.invoke({"query": "¿Cómo configurar Prometheus en Kubernetes?"})
```

### 2. Análisis de Logs
```python
from langchain_community.document_loaders import DirectoryLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter

# Cargar logs
loader = DirectoryLoader('/var/log/', glob='**/*.log')
documents = loader.load()

# Dividir en chunks
text_splitter = RecursiveCharacterTextSplitter(
    chunk_size=1000,
    chunk_overlap=200
)
chunks = text_splitter.split_documents(documents)

# Crear RAG para análisis
vectorstore = Chroma.from_documents(chunks, embeddings)
```

### 3. Documentación Técnica Asistida
```python
# Cargar documentación de proyectos
from langchain_community.document_loaders import UnstructuredMarkdownLoader

from pathlib import Path

docs = []
for md_file in [Path("README.md"), Path("CONTRIBUTING.md"), *Path("docs").rglob("*.md")]:
    loader = UnstructuredMarkdownLoader(str(md_file))
    docs.extend(loader.load())

# RAG para responder sobre el proyecto
qa = RetrievalQA.from_chain_type(
    llm=OllamaLLM(model="mistral"),
    retriever=Chroma.from_documents(docs, embeddings).as_retriever()
)
```

## Frameworks y Herramientas

### LangChain
Framework más popular para RAG con Python.

**Ventajas:**
- Amplia integración con LLMs y vector DBs
- Componentes modulares (chains, agents)
- Gran comunidad y documentación

**Instalación:**
```bash
pip install langchain langchain-classic langchain-community langchain-chroma langchain-ollama langchain-openai langchain-text-splitters chromadb unstructured markdown rank_bm25
```

### LlamaIndex
Especializado en indexación y consulta de documentos.

**Ventajas:**
- Optimizado para grandes volúmenes de datos
- Indexación eficiente
- Soporte para múltiples backends

**Instalación:**
```bash
pip install llama-index
```

### Haystack
Framework de búsqueda y RAG de Deepset.

**Ventajas:**
- Pipelines flexibles
- Integración con Elasticsearch
- Soporte para semantic search

## Optimización de RAG

### 1. Chunking Strategy
```python
# Estrategia recursiva con overlap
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

# Usar LLM para reordenar resultados
compressor = LLMListwiseRerank.from_llm(ChatOllama(model="llama3.2"), top_n=3)
compression_retriever = ContextualCompressionRetriever(
    base_compressor=compressor,
    base_retriever=vectorstore.as_retriever()
)
```

### 3. Hybrid Search
```python
# Combinar búsqueda semántica con keyword search
from langchain_community.retrievers import BM25Retriever  # requiere rank_bm25
from langchain_classic.retrievers import EnsembleRetriever

bm25_retriever = BM25Retriever.from_documents(docs)
ensemble_retriever = EnsembleRetriever(
    retrievers=[bm25_retriever, vectorstore.as_retriever()],
    weights=[0.3, 0.7]
)
```

## Métricas de Evaluación

### 1. Calidad de las respuestas
```python
from langchain_classic.evaluation import QAEvalChain

# Compara las respuestas generadas con las esperadas
eval_chain = QAEvalChain.from_llm(llm)
results = eval_chain.evaluate(
    examples=test_cases,
    predictions=predictions
)
```

### 2. Latencia
```python
import time

start = time.time()
response = qa_chain.invoke({"query": query})
latency = time.time() - start
print(f"Latencia: {latency:.2f}s")
```

### 3. Costos
```python
# Solo cuenta llamadas a modelos de OpenAI; con Ollama devuelve cero
from langchain_community.callbacks import get_openai_callback

with get_openai_callback() as cb:
    response = qa_chain.invoke({"query": query})
    print(f"Tokens: {cb.total_tokens}")
    print(f"Costo: ${cb.total_cost}")
```

## Arquitectura en Producción

### Docker Compose
```yaml
services:
  rag-api:
    image: rag-service:latest
    ports:
      - "127.0.0.1:8000:8000"  # solo en local: la API no tiene autenticación
    environment:
      - OLLAMA_HOST=ollama:11434
      - CHROMA_HOST=chromadb:8000
    depends_on:
      - ollama
      - chromadb

  ollama:
    image: ollama/ollama:latest
    ports:
      - "127.0.0.1:11434:11434"  # sin autenticación: no lo expongas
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

## Mejores Prácticas

### 1. Seguridad
- **Sanitización de inputs**: Validar consultas de usuarios
- **Control de acceso**: Implementar autenticación para RAG API
- **Encriptación**: Proteger datos sensibles en vector DB

### 2. Rendimiento
- **Caché de embeddings**: Evitar recalcular embeddings repetidos
- **Batch processing**: Procesar documentos en lotes
- **Indexación incremental**: Actualizar solo documentos nuevos/modificados

### 3. Monitoreo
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

### Problema: Respuestas irrelevantes
**Solución:**
- Ajustar tamaño de chunks
- Mejorar calidad de embeddings
- Usar reranking

### Problema: Alta latencia
**Solución:**
- Implementar caché
- Reducir número de documentos recuperados
- Usar índices aproximados (ANN)

### Problema: Costos elevados
**Solución:**
- Usar modelos locales (Ollama)
- Implementar caché de respuestas
- Optimizar número de tokens en contexto

## Referencias

- [LangChain Documentation](https://docs.langchain.com/oss/python/langchain/quickstart)
- [LlamaIndex](https://developers.llamaindex.ai/python/framework/)
- [RAG Paper - Lewis et al.](https://arxiv.org/abs/2005.11401)
- [Chroma DB](https://www.trychroma.com/)
- [Ollama: llama3.2](https://ollama.com/library/llama3.2)
- [Generación de Contenido Técnico con LLMs](contenido_tecnico.md)

## Próximos Pasos

- [Vector Databases](vector_databases.md) - Profundizar en bases de datos vectoriales
- [Ollama Basics](ollama_basics.md) - Modelos LLM locales
- [Model Evaluation](model_evaluation.md) - Evaluación de rendimiento
