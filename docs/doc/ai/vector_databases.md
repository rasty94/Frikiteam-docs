---
title: "Vector Databases para IA"
description: "Introducción práctica a las bases de datos vectoriales para IA: embeddings, índices HNSW/IVF y comparativa de Chroma, Milvus, Weaviate, Pinecone y Qdrant."
updated: 2026-12-26
tags: ['ai', 'vector-db']
difficulty: beginner
estimated_time: 28 min
category: Inteligencia Artificial
status: published
last_reviewed: 2026-12-26
prerequisites: ["Python básico"]
reviewers: ["@rasty94"]
contributors: ["@rasty94"]
---

# Bases de Datos Vectoriales

## El problema

Cuando quieres buscar en tu documentación o en miles de logs por *significado* y no por coincidencia literal de palabras, un `LIKE '%...%'` en SQL se queda corto enseguida. Para eso existen las **bases de datos vectoriales**: almacenan e indexan *embeddings* de alta dimensionalidad para resolver búsqueda semántica, RAG y similitud en milisegundos.

## ¿Por qué Vector Databases?

### Diferencia con Bases de Datos Tradicionales

| Característica | BD Tradicional | Vector DB |
|----------------|----------------|-----------|
| Búsqueda | Exacta (WHERE x=y) | Similitud semántica (k-NN) |
| Índices | B-Tree, Hash | HNSW, IVF, LSH |
| Datos | Estructurados | Embeddings (vectores) |
| Latencia | ms | ms (con ANN) |
| Escalabilidad | Vertical/Horizontal | Horizontal optimizada |

### Ejemplo Práctico
```python
# Búsqueda tradicional
# SELECT * FROM docs WHERE title = 'Kubernetes'

# Búsqueda vectorial (semántica)
query_vector = embed("contenedores y orquestación")
results = vector_db.search(query_vector, top_k=5)
# Retorna: Kubernetes, Docker Swarm, Nomad, ECS, Mesos
```

## Principales Vector Databases

### 1. Chroma

**Descripción**: Vector DB open-source, ligera y fácil de usar.

**Características:**
- Embeddings integrados con OpenAI, Sentence Transformers
- Almacenamiento local o cliente-servidor
- Integración nativa con LangChain/LlamaIndex

**Instalación y Uso:**
```python
# pip install chromadb

import chromadb

# Cliente local
client = chromadb.PersistentClient(path="./chroma_data")

# Crear colección
collection = client.create_collection("docs")

# Añadir documentos
collection.add(
    documents=["Kubernetes es un orquestador", "Docker es un contenedor"],
    metadatas=[{"source": "k8s"}, {"source": "docker"}],
    ids=["id1", "id2"]
)

# Buscar
results = collection.query(
    query_texts=["contenedores"],
    n_results=2
)
```

**Caso de Uso**: Prototipos, aplicaciones pequeñas/medianas, desarrollo local.

### 2. Milvus

**Descripción**: Vector DB de alto rendimiento para producción a escala.

**Características:**
- Soporte para miles de millones de vectores
- GPU acceleration
- Distribución horizontal nativa
- Múltiples índices (HNSW, IVF, SCANN)

**Instalación con Docker:**
```bash
curl -sfL https://raw.githubusercontent.com/milvus-io/milvus/master/scripts/standalone_embed.sh -o standalone_embed.sh
bash standalone_embed.sh start
```

Script oficial de Milvus Standalone (un solo contenedor con etcd embebido; puerto 19530). Para un despliegue con Docker Compose o en clúster, sigue la guía de instalación oficial: <https://milvus.io/docs/install_standalone-docker-compose.md>.

**Uso con Python:**
```python
from pymilvus import connections, Collection, FieldSchema, CollectionSchema, DataType

# Conectar
connections.connect("default", host="localhost", port="19530")

# Definir schema
fields = [
    FieldSchema(name="id", dtype=DataType.INT64, is_primary=True, auto_id=True),
    FieldSchema(name="embedding", dtype=DataType.FLOAT_VECTOR, dim=768),
    FieldSchema(name="text", dtype=DataType.VARCHAR, max_length=500)
]
schema = CollectionSchema(fields, "Document embeddings")
collection = Collection("docs", schema)

# Crear índice
index_params = {
    "metric_type": "L2",
    "index_type": "IVF_FLAT",
    "params": {"nlist": 128}
}
collection.create_index("embedding", index_params)

# Insertar
collection.insert([
    [embedding_vector],
    ["Kubernetes documentation"]
])
collection.load()  # Milvus exige cargar la colección en memoria antes de buscar

# Buscar
search_params = {"metric_type": "L2", "params": {"nprobe": 10}}
results = collection.search(
    data=[query_vector],
    anns_field="embedding",
    param=search_params,
    limit=10
)
```

**Caso de Uso**: Producción a gran escala, millones de vectores, búsqueda en tiempo real.

### 3. Weaviate

**Descripción**: Vector DB con soporte para GraphQL y esquemas de datos.

**Características:**
- RESTful y GraphQL APIs
- Vectorización automática integrada
- Filtrado por metadatos avanzado
- Soporte para multi-tenancy

**Instalación con Docker:**
```bash
docker run -d \
  -p 127.0.0.1:8080:8080 -p 127.0.0.1:50051:50051 \
  -e QUERY_DEFAULTS_LIMIT=25 \
  -e AUTHENTICATION_ANONYMOUS_ACCESS_ENABLED=true \
  -e PERSISTENCE_DATA_PATH='/var/lib/weaviate' \
  cr.weaviate.io/semitechnologies/weaviate:1.40.0
```

**Uso con Python:**
```python
import weaviate
from weaviate.classes.config import Configure, Property, DataType

client = weaviate.connect_to_local()  # HTTP 8080 y gRPC 50051

# Crear colección (schema), con vectores aportados por ti
client.collections.create(
    "Document",
    vector_config=Configure.Vectors.self_provided(),
    properties=[
        Property(name="content", data_type=DataType.TEXT),
        Property(name="source", data_type=DataType.TEXT),
    ],
)
docs = client.collections.use("Document")

# Insertar
docs.data.insert(
    properties={"content": "Kubernetes orchestrates containers", "source": "k8s-docs"},
    vector=embedding_vector,
)

# Buscar
result = docs.query.near_vector(near_vector=query_vector, limit=5)

client.close()
```

**Caso de Uso**: Aplicaciones con datos estructurados y no estructurados, necesidad de GraphQL.

### 4. Pinecone

**Descripción**: Vector DB completamente gestionado (cloud).

**Características:**
- Managed service (sin infraestructura)
- Alta disponibilidad
- Escalado automático
- Pricing por uso

**Uso:**
```python
from pinecone import Pinecone, ServerlessSpec

pc = Pinecone(api_key="YOUR_API_KEY")

# Crear índice (serverless)
pc.create_index(
    name="docs",
    dimension=768,
    metric="cosine",
    spec=ServerlessSpec(cloud="aws", region="us-east-1"),
)
index = pc.Index("docs")

# Insertar
index.upsert([
    ("id1", embedding_vector, {"text": "Kubernetes guide"})
])

# Buscar
results = index.query(
    vector=query_vector,
    top_k=10,
    include_metadata=True
)
```

**Caso de Uso**: Startups, aplicaciones cloud-native, evitar gestión de infraestructura.

### 5. Qdrant

**Descripción**: Vector DB open-source con enfoque en rendimiento.

**Características:**
- Escrito en Rust (alto rendimiento)
- Filtrado por payload eficiente
- RESTful API y gRPC
- Soporte para sparse vectors

**Instalación con Docker:**
```bash
# Sin autenticación por defecto: publica el puerto solo en local
docker run -p 127.0.0.1:6333:6333 qdrant/qdrant
```

**Uso:**
```python
from qdrant_client import QdrantClient
from qdrant_client.models import Distance, VectorParams, PointStruct

client = QdrantClient("localhost", port=6333)

# Crear colección
client.create_collection(
    collection_name="docs",
    vectors_config=VectorParams(size=768, distance=Distance.COSINE)
)

# Insertar
client.upsert(
    collection_name="docs",
    points=[
        PointStruct(
            id=1,
            vector=embedding_vector,
            payload={"text": "Kubernetes documentation"}
        )
    ]
)

# Buscar
results = client.query_points(
    collection_name="docs",
    query=query_vector,
    limit=5
).points
```

**Caso de Uso**: Aplicaciones on-premise, alto rendimiento, control total.

## Comparativa Técnica

| Vector DB | Despliegue | Licencia del código |
|-----------|------------|---------------------|
| Chroma | Local/Self-hosted | Apache-2.0 |
| Milvus | Self-hosted | Apache-2.0 |
| Weaviate | Cloud/Self-hosted | BSD-3-Clause o Weaviate License, según el componente |
| Pinecone | Servicio gestionado | Propietaria |
| Qdrant | Self-hosted/Cloud | Apache-2.0 |

## Algoritmos de Indexación

### 1. HNSW (Hierarchical Navigable Small World)
- **Ventajas**: Alta precisión, búsqueda rápida
- **Desventajas**: Mayor uso de memoria
- **Uso**: Producción de alto rendimiento

### 2. IVF (Inverted File Index)
- **Ventajas**: Balance precisión/velocidad
- **Desventajas**: Requiere entrenamiento
- **Uso**: Datasets grandes (>1M vectores)

### 3. LSH (Locality-Sensitive Hashing)
- **Ventajas**: Escalabilidad extrema
- **Desventajas**: Menor precisión
- **Uso**: Búsquedas aproximadas en miles de millones de vectores

## Arquitectura en Kubernetes

!!! warning "Orientativo"
    Este manifiesto es solo ilustrativo: no es un despliegue soportado de Milvus. En Kubernetes Milvus se instala con el Milvus Operator o el chart de Helm oficial, que gestionan etcd, almacenamiento de objetos y mensajería.


```yaml
apiVersion: v1
kind: PersistentVolumeClaim
metadata:
  name: milvus-pvc
spec:
  accessModes:
    - ReadWriteOnce
  resources:
    requests:
      storage: 100Gi
---
apiVersion: apps/v1
kind: StatefulSet
metadata:
  name: milvus
spec:
  serviceName: milvus
  replicas: 3
  selector:
    matchLabels:
      app: milvus
  template:
    metadata:
      labels:
        app: milvus
    spec:
      containers:
      - name: milvus
        image: milvusdb/milvus:latest
        ports:
        - containerPort: 19530
        volumeMounts:
        - name: data
          mountPath: /var/lib/milvus
        resources:
          requests:
            memory: "8Gi"
            cpu: "4"
          limits:
            memory: "16Gi"
            cpu: "8"
  volumeClaimTemplates:
  - metadata:
      name: data
    spec:
      accessModes: ["ReadWriteOnce"]
      resources:
        requests:
          storage: 100Gi
```

## Métricas de Rendimiento

### Latencia de Búsqueda
```python
import time
import numpy as np

def benchmark_search(vector_db, query_vector, iterations=100):
    latencies = []
    for _ in range(iterations):
        start = time.time()
        vector_db.search(query_vector, top_k=10)
        latencies.append(time.time() - start)
    
    return {
        "avg_latency": np.mean(latencies),
        "p50": np.percentile(latencies, 50),
        "p95": np.percentile(latencies, 95),
        "p99": np.percentile(latencies, 99)
    }
```

### Recall (Precisión)
```python
def calculate_recall(true_neighbors, retrieved_neighbors, k=10):
    """
    Recall: % de vecinos verdaderos recuperados
    """
    true_set = set(true_neighbors[:k])
    retrieved_set = set(retrieved_neighbors[:k])
    recall = len(true_set & retrieved_set) / k
    return recall
```

## Mejores Prácticas

### 1. Elección de Dimensionalidad
```python
# Embeddings más pequeños = mejor rendimiento
from sentence_transformers import SentenceTransformer

# 384 dimensiones (rápido)
model_small = SentenceTransformer('all-MiniLM-L6-v2')

# 768 dimensiones (más preciso)
model_large = SentenceTransformer('all-mpnet-base-v2')
```

### 2. Batch Processing
```python
# Insertar en lotes para mejor rendimiento
batch_size = 100
for i in range(0, len(documents), batch_size):
    batch = documents[i:i+batch_size]
    embeddings = model.encode(batch)
    collection.add(ids=[str(i + j) for j in range(len(batch))], embeddings=embeddings, documents=batch)
```

### 3. Monitoreo
```python
from prometheus_client import Gauge, Histogram

vector_db_size = Gauge('vector_db_documents', 'Total documents in vector DB')
search_latency = Histogram('vector_search_duration_seconds', 'Search latency')

@search_latency.time()
def search_vectors(query):
    return collection.query(query)

# Actualizar métricas
vector_db_size.set(collection.count())
```

## Casos de Uso Avanzados

### 1. Multi-modal Search
```python
# Búsqueda combinando texto e imágenes
from sentence_transformers import SentenceTransformer

clip_model = SentenceTransformer('clip-ViT-B-32')

# Embedding de imagen
image_embedding = clip_model.encode(image)

# Búsqueda cruzada: imagen → textos similares
results = collection.query(image_embedding, n_results=10)
```

### 2. Filtrado Híbrido
```python
# Combinar búsqueda vectorial con filtros
results = collection.query(
    query_embeddings=[query_vector],
    n_results=20,
    where={"$and": [{"source": "kubernetes-docs"}, {"year": {"$gte": 2023}}]}
)
```

### 3. Reranking con Cross-Encoders
```python
from sentence_transformers import CrossEncoder

# 1. Búsqueda vectorial inicial (rápida, top 100)
candidates = collection.query(query_embeddings=[query_vector], n_results=100)["documents"][0]

# 2. Reranking con cross-encoder (preciso, top 10)
reranker = CrossEncoder('cross-encoder/ms-marco-MiniLM-L-6-v2')
scores = reranker.predict([(query, doc) for doc in candidates])
top_docs = sorted(zip(scores, candidates), reverse=True)[:10]
```

## Troubleshooting

### Problema: Búsquedas lentas
**Soluciones:**
- Cambiar a índice HNSW
- Reducir dimensionalidad de embeddings
- Aumentar recursos (CPU/memoria)
- Implementar caché

### Problema: Baja precisión (recall)
**Soluciones:**
- Usar embeddings de mayor calidad
- Ajustar parámetros del índice (nprobe, ef_search)
- Implementar reranking
- Limpiar datos de entrenamiento

### Problema: Alto consumo de memoria
**Soluciones:**
- Usar cuantización (int8, binary)
- Reducir dimensionalidad (PCA)
- Particionar en múltiples colecciones
- Usar almacenamiento en disco (mmap)

## Referencias

- [Chroma](https://www.trychroma.com/)
- [Milvus](https://milvus.io/)
- [Weaviate](https://weaviate.io/)
- [Pinecone](https://www.pinecone.io/)
- [Qdrant](https://qdrant.tech/)
- [HNSW Paper](https://arxiv.org/abs/1603.09320)
- [Licencia de Chroma](https://github.com/chroma-core/chroma/blob/main/LICENSE)
- [Licencia de Milvus](https://github.com/milvus-io/milvus/blob/master/LICENSE)
- [Licencia de Weaviate](https://github.com/weaviate/weaviate/blob/main/LICENSE)
- [Licencia de Qdrant](https://github.com/qdrant/qdrant/blob/master/LICENSE)
- [Pinecone: documentación](https://docs.pinecone.io/)

## Próximos Pasos

- [RAG Basics](rag_basics.md) - Implementar RAG con vector databases
- [Model Evaluation](model_evaluation.md) - Evaluar calidad de embeddings
- [Ollama Basics](ollama_basics.md) - Generar embeddings locales
