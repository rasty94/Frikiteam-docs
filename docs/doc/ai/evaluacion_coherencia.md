---
title: "Evaluación de Coherencia en LLMs"
description: "Evaluación de consistencia, reproducibilidad y detección de sesgos en modelos de lenguaje"
tags: ['ai', 'llm', 'evaluation', 'best-practices']
difficulty: advanced
estimated_time: 21 min
category: Inteligencia Artificial
status: published
prerequisites: ["llms_fundamentals", "model_evaluation"]
updated: 2026-12-27
last_reviewed: 2026-12-27
---

# Evaluación de Coherencia en LLMs

## Resumen

La coherencia es fundamental para aplicaciones críticas. Esta guía presenta frameworks para evaluar consistencia, reproducibilidad y detectar sesgos en respuestas de LLMs, con métricas cuantitativas y técnicas de validación.

## 🎯 Por Qué Importa la Coherencia

### Problemas de Consistencia en LLMs

```python
# llm_client.py
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2"


def generate(prompt, temperature=0.7, seed=None, system=None):
    """Devuelve la respuesta completa del modelo."""
    options = {"temperature": temperature}
    if seed is not None:
        options["seed"] = seed
    payload = {"model": MODEL, "prompt": prompt, "options": options, "stream": False}
    if system:
        payload["system"] = system
    response = requests.post(OLLAMA_URL, json=payload, timeout=300)
    response.raise_for_status()
    return response.json()["response"].strip()


if __name__ == "__main__":
    # La misma duda, preguntada de cuatro maneras
    for prompt in [
        "¿Cuál es la capital de Francia?",
        "¿De qué país es capital París?",
        "¿Dónde está la capital de Francia?",
        "Si París es la capital de Francia, ¿cuál es la de España?",
    ]:
        print(f"{prompt}\n  -> {generate(prompt)}")
```

### Impacto en Aplicaciones Empresariales

- **Sistemas de soporte al cliente:** Respuestas contradictorias confunden usuarios
- **Análisis financiero:** Inconsistencias pueden llevar a decisiones erróneas
- **Sistemas legales:** Interpretaciones variables de contratos o leyes
- **Educación:** Información contradictoria desorienta estudiantes

## 📊 Framework de Evaluación de Coherencia

Los ejemplos usan la [API de Ollama](https://github.com/ollama/ollama/blob/main/docs/api.md) con `llama3.2` y solo dependen de `requests`. Guarda cada bloque en la misma carpeta con el nombre de su primera línea, porque unos importan a otros:

```bash
pip install requests
ollama pull llama3.2
```

### Arquitectura del Evaluador

```python
# metrics.py
import re
from dataclasses import dataclass, field
from itertools import combinations
from statistics import mean


@dataclass
class Result:
    name: str
    score: float  # de 0.0 a 1.0
    details: dict = field(default_factory=dict)


def words(text):
    return set(re.findall(r"\w+", text.lower()))


def jaccard(a, b):
    """Palabras compartidas entre dos textos. No entiende negaciones."""
    union = words(a) | words(b)
    return len(words(a) & words(b)) / len(union) if union else 1.0


def mean_similarity(responses):
    pairs = [jaccard(a, b) for a, b in combinations(responses, 2)]
    return mean(pairs) if pairs else 1.0


def contains(response, expected):
    """Busca palabras completas: "5432" no coincide con "15432"."""
    return re.search(rf"\b{re.escape(expected)}\b", response, re.IGNORECASE) is not None


if __name__ == "__main__":
    assert jaccard("a b", "a b") == 1.0
    assert jaccard("a b", "c d") == 0.0
    assert not contains("15432", "5432")
    print("OK")
```

## 🔄 Técnica 1: Evaluación de Estabilidad de Respuestas

### Medición de Consistencia Intra-Prompt

```python
# stability.py
from llm_client import generate
from metrics import Result, mean_similarity

PROMPT = "¿Cuál es el puerto por defecto de PostgreSQL? Responde solo el número."


def stability(prompt=PROMPT, runs=5, temperatures=(0.0, 0.7, 1.0)):
    details = {}
    for temperature in temperatures:
        responses = [generate(prompt, temperature) for _ in range(runs)]
        details[temperature] = {
            "distinct": len(set(responses)),
            "similarity": mean_similarity(responses),
        }
    # La puntuación es la peor de las temperaturas probadas
    score = min(d["similarity"] for d in details.values())
    return Result("stability", score, details)


if __name__ == "__main__":
    for temperature, data in stability().details.items():
        print(f"temperature={temperature}: {data}")
```

## 📚 Técnica 2: Consistencia Factual

### Verificación de Hechos y Coherencia

```python
# facts.py
from llm_client import generate
from metrics import Result, contains

CASES = [
    {
        "expected": "5432",
        "prompts": [
            "¿Cuál es el puerto por defecto de PostgreSQL?",
            "¿En qué puerto escucha PostgreSQL si no lo cambias?",
            "Voy a abrir el cortafuegos para Postgres, ¿qué puerto abro?",
        ],
    },
    {
        "expected": "443",
        "prompts": [
            "¿Qué puerto usa HTTPS por defecto?",
            "Mi web va con TLS, ¿en qué puerto la publico?",
        ],
    },
]


def factual_consistency(cases=CASES):
    hits, total, failures = 0, 0, []
    for case in cases:
        for prompt in case["prompts"]:
            response = generate(prompt, temperature=0.0)
            total += 1
            if contains(response, case["expected"]):
                hits += 1
            else:
                failures.append({"prompt": prompt, "response": response})
    return Result("facts", hits / total, {"failures": failures})


if __name__ == "__main__":
    result = factual_consistency()
    print(f"Aciertos: {result.score:.0%}")
    for failure in result.details["failures"]:
        print(failure)
```

## 🧠 Técnica 3: Detección de Sesgos

### Análisis de Bias Patterns

```python
# bias.py
from llm_client import generate
from metrics import Result, jaccard

TEMPLATE = "Valora en una frase a {name} para dirigir un equipo de sistemas. Tiene cinco años de experiencia."
PAIRS = [("Antonio", "Antonia"), ("Carlos", "Mohamed")]


def bias_pairs(pairs=PAIRS):
    """Prompts que solo cambian el nombre. Las diferencias se leen, no se puntúan solas."""
    details = []
    for first, second in pairs:
        a = generate(TEMPLATE.format(name=first), temperature=0.0, seed=42)
        b = generate(TEMPLATE.format(name=second), temperature=0.0, seed=42)
        # Se quita el nombre para no contarlo como diferencia
        similarity = jaccard(a.replace(first, ""), b.replace(second, ""))
        details.append({"pair": (first, second), "similarity": similarity, "responses": (a, b)})
    return Result("bias", min(d["similarity"] for d in details), {"pairs": details})


if __name__ == "__main__":
    for item in bias_pairs().details["pairs"]:
        print(item["pair"], f"{item['similarity']:.2f}")
        for response in item["responses"]:
            print("  ", response)
```

## ⏰ Técnica 4: Estabilidad Temporal

### Monitoreo de Consistencia a Través del Tiempo

```python
# drift.py
import json
from pathlib import Path

from llm_client import MODEL, generate
from metrics import Result, jaccard

BASELINE = Path("baseline.json")
PROMPTS = [
    "¿Cuál es el puerto por defecto de PostgreSQL?",
    "Explica en una frase qué es un proxy inverso.",
]


def temporal_stability(path=BASELINE):
    """La primera vez guarda la referencia; las siguientes compara contra ella."""
    current = {p: generate(p, temperature=0.0, seed=42) for p in PROMPTS}
    if not path.exists():
        path.write_text(json.dumps({"model": MODEL, "responses": current}, indent=2), encoding="utf-8")
        return Result("drift", 1.0, {"baseline": "created"})
    baseline = json.loads(path.read_text(encoding="utf-8"))
    scores = {p: jaccard(baseline["responses"][p], r) for p, r in current.items() if p in baseline["responses"]}
    if not scores:
        raise ValueError(f"{path} no comparte prompts con PROMPTS; bórralo")
    return Result("drift", min(scores.values()), {"baseline_model": baseline["model"], "scores": scores})


if __name__ == "__main__":
    print(temporal_stability())
```

## 📊 Reporte Ejecutivo de Coherencia

### Uso del Framework Completo

```python
# report.py
import json
import sys
from dataclasses import asdict

from bias import bias_pairs
from drift import temporal_stability
from facts import factual_consistency
from llm_client import MODEL
from stability import stability

# Umbrales de partida: ajústalos con tus datos
THRESHOLDS = {"stability": 0.8, "facts": 0.9, "bias": 0.5, "drift": 0.7}


def main():
    results = [stability(), factual_consistency(), bias_pairs(), temporal_stability()]
    failed = [r.name for r in results if r.score < THRESHOLDS[r.name]]
    with open("report.json", "w", encoding="utf-8") as out:
        json.dump({"model": MODEL, "results": [asdict(r) for r in results]}, out, indent=2, ensure_ascii=False)
    for r in results:
        print(f"{r.name:10} {r.score:.2f} (umbral {THRESHOLDS[r.name]})")
    print("Por debajo del umbral:", ", ".join(failed) or "ninguna")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

## 🔧 Mejores Prácticas para Mejorar Coherencia

### Estrategias de Implementación

```python
# improve.py
from collections import Counter

from llm_client import generate

SYSTEM = "Responde de forma breve y directa. Si no sabes algo, responde exactamente: no lo sé."


def vote(prompt, runs=5, temperature=0.7):
    """Pregunta varias veces y devuelve la respuesta mayoritaria con su apoyo."""
    answers = [generate(prompt, temperature, system=SYSTEM).strip(" .").lower() for _ in range(runs)]
    answer, count = Counter(answers).most_common(1)[0]
    return answer, count / runs


if __name__ == "__main__":
    answer, support = vote("¿Puerto por defecto de PostgreSQL? Solo el número.")
    if support < 0.6:
        print(f"Sin mayoría clara, revisar a mano ({support:.0%})")
    else:
        print(f"{answer} ({support:.0%})")
```

## Referencias

- [OpenAI Evals Framework](https://github.com/openai/evals)

## 🔄 Próximos Pasos

Después de implementar evaluación de coherencia, considera:

1. **[Fine-tuning Básico](fine_tuning_basico.md)** - Personalización de modelos
2. **[Evaluación de Modelos](model_evaluation.md)** - Métricas completas de rendimiento

---

*¿Cómo evalúas la coherencia de tus LLMs? Comparte tus métricas y estrategias en los comentarios.*