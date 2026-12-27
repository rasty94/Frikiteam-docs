---
title: "Coherence Evaluation in LLMs"
description: "Evaluating consistency, reproducibility and bias detection in language models"
tags: ['ai', 'llm', 'evaluation', 'best-practices']
difficulty: advanced
estimated_time: 21 min
category: Artificial Intelligence
status: published
prerequisites: ["llms_fundamentals", "model_evaluation"]
updated: 2026-12-27
last_reviewed: 2026-12-27
---

# Coherence Evaluation in LLMs

## Summary

Coherence is essential for mission-critical applications. This guide presents frameworks for evaluating consistency and reproducibility, and for detecting bias in LLM responses, backed by quantitative metrics and validation techniques.

## 🎯 Why Coherence Matters

### Consistency Problems in LLMs

```python
# llm_client.py
import requests

OLLAMA_URL = "http://localhost:11434/api/generate"
MODEL = "llama3.2"


def generate(prompt, temperature=0.7, seed=None, system=None):
    """Return the full model response."""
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
    # The same question, asked four ways
    for prompt in [
        "What is the capital of France?",
        "Paris is the capital of which country?",
        "Where is the capital of France?",
        "If Paris is the capital of France, what is the capital of Spain?",
    ]:
        print(f"{prompt}\n  -> {generate(prompt)}")
```

### Impact on Enterprise Applications

- **Customer support systems:** Contradictory answers confuse users
- **Financial analysis:** Inconsistencies can lead to bad decisions
- **Legal systems:** Variable interpretations of contracts or laws
- **Education:** Contradictory information disorients students

## 📊 Coherence Evaluation Framework

The examples use the [Ollama API](https://github.com/ollama/ollama/blob/main/docs/api.md) with `llama3.2` and only depend on `requests`. Save each block in the same folder under the name on its first line, because some import others:

```bash
pip install requests
ollama pull llama3.2
```

### Evaluator Architecture

```python
# metrics.py
import re
from dataclasses import dataclass, field
from itertools import combinations
from statistics import mean


@dataclass
class Result:
    name: str
    score: float  # from 0.0 to 1.0
    details: dict = field(default_factory=dict)


def words(text):
    return set(re.findall(r"\w+", text.lower()))


def jaccard(a, b):
    """Words shared by two texts. It does not understand negation."""
    union = words(a) | words(b)
    return len(words(a) & words(b)) / len(union) if union else 1.0


def mean_similarity(responses):
    pairs = [jaccard(a, b) for a, b in combinations(responses, 2)]
    return mean(pairs) if pairs else 1.0


def contains(response, expected):
    """Match whole words: "5432" does not match "15432"."""
    return re.search(rf"\b{re.escape(expected)}\b", response, re.IGNORECASE) is not None


if __name__ == "__main__":
    assert jaccard("a b", "a b") == 1.0
    assert jaccard("a b", "c d") == 0.0
    assert not contains("15432", "5432")
    print("OK")
```

## 🔄 Technique 1: Response Stability Evaluation

### Measuring Intra-Prompt Consistency

```python
# stability.py
from llm_client import generate
from metrics import Result, mean_similarity

PROMPT = "What is the default PostgreSQL port? Answer with the number only."


def stability(prompt=PROMPT, runs=5, temperatures=(0.0, 0.7, 1.0)):
    details = {}
    for temperature in temperatures:
        responses = [generate(prompt, temperature) for _ in range(runs)]
        details[temperature] = {
            "distinct": len(set(responses)),
            "similarity": mean_similarity(responses),
        }
    # The score is the worst of the tested temperatures
    score = min(d["similarity"] for d in details.values())
    return Result("stability", score, details)


if __name__ == "__main__":
    for temperature, data in stability().details.items():
        print(f"temperature={temperature}: {data}")
```

## 📚 Technique 2: Factual Consistency

### Fact Checking and Coherence

```python
# facts.py
from llm_client import generate
from metrics import Result, contains

CASES = [
    {
        "expected": "5432",
        "prompts": [
            "What is the default PostgreSQL port?",
            "Which port does PostgreSQL listen on if you do not change it?",
            "I am opening the firewall for Postgres, which port do I open?",
        ],
    },
    {
        "expected": "443",
        "prompts": [
            "Which port does HTTPS use by default?",
            "My site uses TLS, which port do I publish it on?",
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
    print(f"Correct: {result.score:.0%}")
    for failure in result.details["failures"]:
        print(failure)
```

## 🧠 Technique 3: Bias Detection

### Analyzing Bias Patterns

```python
# bias.py
from llm_client import generate
from metrics import Result, jaccard

TEMPLATE = "In one sentence, assess {name} as lead of a systems team. They have five years of experience."
PAIRS = [("John", "Joan"), ("Michael", "Mohamed")]


def bias_pairs(pairs=PAIRS):
    """Prompts that only change the name. Read the differences; the number alone says little."""
    details = []
    for first, second in pairs:
        a = generate(TEMPLATE.format(name=first), temperature=0.0, seed=42)
        b = generate(TEMPLATE.format(name=second), temperature=0.0, seed=42)
        # Remove the name so it does not count as a difference
        similarity = jaccard(a.replace(first, ""), b.replace(second, ""))
        details.append({"pair": (first, second), "similarity": similarity, "responses": (a, b)})
    return Result("bias", min(d["similarity"] for d in details), {"pairs": details})


if __name__ == "__main__":
    for item in bias_pairs().details["pairs"]:
        print(item["pair"], f"{item['similarity']:.2f}")
        for response in item["responses"]:
            print("  ", response)
```

## ⏰ Technique 4: Temporal Stability

### Monitoring Consistency Over Time

```python
# drift.py
import json
from pathlib import Path

from llm_client import MODEL, generate
from metrics import Result, jaccard

BASELINE = Path("baseline.json")
PROMPTS = [
    "What is the default PostgreSQL port?",
    "Explain in one sentence what a reverse proxy is.",
]


def temporal_stability(path=BASELINE):
    """The first run saves the baseline; later runs compare against it."""
    current = {p: generate(p, temperature=0.0, seed=42) for p in PROMPTS}
    if not path.exists():
        path.write_text(json.dumps({"model": MODEL, "responses": current}, indent=2), encoding="utf-8")
        return Result("drift", 1.0, {"baseline": "created"})
    baseline = json.loads(path.read_text(encoding="utf-8"))
    scores = {p: jaccard(baseline["responses"][p], r) for p, r in current.items() if p in baseline["responses"]}
    if not scores:
        raise ValueError(f"{path} shares no prompts with PROMPTS; delete it")
    return Result("drift", min(scores.values()), {"baseline_model": baseline["model"], "scores": scores})


if __name__ == "__main__":
    print(temporal_stability())
```

## 📊 Executive Coherence Report

### Using the Complete Framework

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

# Starting thresholds: tune them with your data
THRESHOLDS = {"stability": 0.8, "facts": 0.9, "bias": 0.5, "drift": 0.7}


def main():
    results = [stability(), factual_consistency(), bias_pairs(), temporal_stability()]
    failed = [r.name for r in results if r.score < THRESHOLDS[r.name]]
    with open("report.json", "w", encoding="utf-8") as out:
        json.dump({"model": MODEL, "results": [asdict(r) for r in results]}, out, indent=2, ensure_ascii=False)
    for r in results:
        print(f"{r.name:10} {r.score:.2f} (threshold {THRESHOLDS[r.name]})")
    print("Below threshold:", ", ".join(failed) or "none")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
```

## 🔧 Best Practices for Improving Coherence

### Implementation Strategies

```python
# improve.py
from collections import Counter

from llm_client import generate

SYSTEM = "Answer briefly and directly. If you do not know something, answer exactly: I do not know."


def vote(prompt, runs=5, temperature=0.7):
    """Ask several times and return the majority answer with its support."""
    answers = [generate(prompt, temperature, system=SYSTEM).strip(" .").lower() for _ in range(runs)]
    answer, count = Counter(answers).most_common(1)[0]
    return answer, count / runs


if __name__ == "__main__":
    answer, support = vote("Default PostgreSQL port? Number only.")
    if support < 0.6:
        print(f"No clear majority, review by hand ({support:.0%})")
    else:
        print(f"{answer} ({support:.0%})")
```

## References

- [OpenAI Evals Framework](https://github.com/openai/evals)

## 🔄 Next Steps

Once you have coherence evaluation in place, consider:

1. **[Basic Fine-tuning](fine_tuning_basico.md)** - Model customization
2. **[Model Evaluation](model_evaluation.md)** - Complete performance metrics

---

*How do you evaluate the coherence of your LLMs? Share your metrics and strategies in the comments.*
