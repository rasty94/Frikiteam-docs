---
title: "LLM Model Optimization"
description: "Optimization techniques for running LLMs on limited hardware: quantization, pruning, distillation and deployment strategies"
tags: ['ai', 'llm', 'performance', 'quantization']
difficulty: intermediate
estimated_time: 7 min
category: Artificial Intelligence
status: published
prerequisites: ["llms_fundamentals", "ollama_basics"]
updated: 2026-12-26
last_reviewed: 2026-12-26
---

# LLM Model Optimization

## Overview

Optimizing LLM models is crucial for running large models on limited hardware. This guide covers techniques such as quantization, pruning, distillation and deployment strategies that reduce memory usage and improve performance without significantly sacrificing quality.

## 🎯 Why Optimize LLM Models

### Common Problems Without Optimization

- **Insufficient memory:** Models with 7B-70B parameters require 14-140GB+ of RAM/VRAM
- **Slow speed:** Inference can take seconds per token
- **High costs:** Expensive GPU hardware for deployment
- **Limited scalability:** Difficulty serving multiple users

### Benefits of Optimization

- ✅ **Around a third of the memory** of FP16 with 4-bit quantization
- ✅ **More accessible hardware:** Mid-range GPUs or CPUs
- ✅ **Higher throughput:** More simultaneous users
- ✅ **Lower costs:** Less hardware required

## 🔢 Quantization

### What Is Quantization?

Quantization reduces the precision of the model's weights from float32 (4 bytes) to smaller formats such as float16, int8 or int4, while keeping the model functional.

### Types of Quantization

#### 1. **Post-Training Quantization (PTQ)**
- Applied after training
- Does not require retraining
- Quick and easy to implement

```bash
# The tag states the quantization
ollama pull qwen3:8b-fp16     # 16 GB
ollama pull qwen3:8b-q4_K_M   # 5.2 GB
```

#### 2. **Quantization-Aware Training (QAT)**
- Training takes quantization into account
- Better accuracy but more complex
- Used in critical production systems

### Quantization Levels

| Precision | Memory | Use |
|-----------|---------|-----|
| FP32 | 100% | Training |
| FP16 | 50% | Modern GPUs |
| INT8 | 25% | GPUs, CPUs |
| INT4 | 12.5% | CPUs, edge |

### Practical Implementation

#### With Ollama (GGUF)

```bash
# Ollama does not quantize a GGUF on import: quantize it first with llama.cpp
echo "FROM ./model-Q4_K_M.gguf" > Modelfile
ollama create my-model -f Modelfile
```

#### With llama.cpp

```bash
git clone https://github.com/ggml-org/llama.cpp
cd llama.cpp
pip install -r requirements.txt
cmake -B build && cmake --build build --config Release

# Convert a Hugging Face model to GGUF
python convert_hf_to_gguf.py /path/to/model --outfile model-f16.gguf --outtype f16

# Quantize
./build/bin/llama-quantize model-f16.gguf model-Q4_K_M.gguf Q4_K_M
```

## 🌿 Pruning

### Basic Concept

Pruning removes neural connections that contribute little, reducing the model size without significantly affecting performance.

### Pruning Techniques

#### 1. **Weight Pruning**
- Removes individual weights below a threshold
- Effective but requires subsequent fine-tuning

#### 2. **Structured Pruning**
- Removes entire neurons, layers or attention heads
- More efficient for hardware
- Examples: removing 20-30% of attention heads

#### 3. **KV Cache and Common Prefixes**

The KV cache stores what has already been computed for the context and grows with its length. vLLM can reuse it across requests that share a prefix (*automatic prefix caching*).

## 📊 How Much Memory You Need

As a starting point, the weights take parameters × bits / 8: an 8B model takes about 16 GB in FP16, 8 GB in 8 bits and around 5 GB in Q4_K_M. On top of that comes the KV cache, which depends on the context. The actual size of each tag is in the [Ollama library](https://ollama.com/library/qwen3/tags).

Speed and quality loss depend on the model, the hardware and the task: measure them with `llama-bench` and your own cases.

## 🛠️ Tools and Frameworks

### Optimization Frameworks

#### 1. **GGUF (llama.cpp model format, successor to GGML)**
- llama.cpp quantization format
- Compatible with multiple platforms
- Optimized for CPU and GPU

```bash
python convert_hf_to_gguf.py /path/to/model --outfile /output/model.gguf
```

#### 2. **AWQ (Activation-aware Weight Quantization)**
- Quantization that takes activations into account
- Better accuracy than standard PTQ
- Especially good for GPUs

#### 3. **GPTQ (GPT Quantization)**
- Post-training quantization
- Maintains high quality
- Compatible with [GPTQModel](https://github.com/ModelCloud/GPTQModel)

### Practical Tools

```bash
# Benchmark with llama.cpp
./build/bin/llama-bench -m model.gguf -p 512 -n 128 -t 8

# Memory profiling
python -c "
import torch
from transformers import AutoModel
model = AutoModel.from_pretrained('model')
print(f'Model size: {sum(p.numel() for p in model.parameters()) / 1e6:.1f}M parameters')
print(f'Memory: {torch.cuda.memory_allocated()/1e9:.2f}GB')
"
```

## ⚠️ Considerations and Limitations

### Important Trade-offs

- **Accuracy vs Speed:** More quantization = more speed but less accuracy
- **Quality vs Size:** Smaller models may lose specific capabilities
- **Hardware vs Software:** Optimizations depend on the target hardware

### Common Mistakes

1. **Excessive quantization:** INT2/INT3 can make models unusable
2. **Aggressive pruning:** Removing >50% can cause performance collapse
3. **Ignoring fine-tuning:** Optimized models need subsequent adjustment

### Best Practices

- ✅ **Test thoroughly** after optimizing
- ✅ **Monitor quality** with automated metrics
- ✅ **A/B testing** between optimized versions
- ✅ **Document trade-offs** for stakeholders

## References

- [llama.cpp Documentation](https://github.com/ggml-org/llama.cpp)
- [Hugging Face Optimum](https://huggingface.co/docs/optimum/index)
- [vLLM Performance Guide](https://docs.vllm.ai/en/latest/)
- [GPTQ Paper](https://arxiv.org/abs/2210.17323)

## 📚 Next Steps

After optimizing models, consider:

1. **[Local Chatbots](chatbots_locales.md)** - Building conversational interfaces
2. **[Prompt Engineering](prompt_engineering.md)** - Techniques for better results
3. **[Production Deployment](despliegue_kubernetes.md)** - Serving optimized models at scale

---

*Have you optimized any LLM model? Share your experiences and best practices in the comments.*
