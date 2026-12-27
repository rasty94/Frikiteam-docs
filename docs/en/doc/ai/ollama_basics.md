---
title: "Ollama: Installation and Getting Started"
description: "Complete Ollama guide: installation, local model management, REST APIs, Docker integration and DevOps use cases"
keywords: "ollama, llm, local models, docker, api, devops"
tags: ['ai', 'ollama', 'llm', 'docker', 'api']
category: Artificial Intelligence
updated: 2026-12-27
last_reviewed: 2026-12-27
difficulty: intermediate
status: published
estimated_time: 16 min
prerequisites:
  - "Basic DevOps knowledge"
  - "Basic Python"
---

# Ollama: Installation and Getting Started


Ollama is a tool that simplifies running Large Language Models (LLMs) locally. This guide will help you install and start using Ollama in your DevOps environment.

## 📦 Installation

### macOS
```bash
# Using Homebrew (recommended)
brew install ollama

# Or using the official script
curl -fsSL https://ollama.com/install.sh | sh
```

### Linux
```bash
curl -fsSL https://ollama.com/install.sh | sh
```

### Windows
```powershell
# Using Winget
winget install Ollama.Ollama

# Or download from the official website
```

### Installation verification
```bash
ollama --version
```

## 🚀 Getting Started

### Start Ollama
```bash
# Start the service (runs in background)
ollama serve

# Or on macOS/Linux with launchd/systemd
brew services start ollama  # macOS
sudo systemctl start ollama # Linux
```

### Download your first model
```bash
# List available models
ollama list

# Download a small model to start
ollama pull llama3.2

# Popular models
ollama pull llama3.2          # 3B parameters, good balance
ollama pull codellama       # Specialized in code
ollama pull mistral         # Efficient model
ollama pull phi             # Very small, fast
```

### Run a model
```bash
# Interactive mode
ollama run llama3.2

# Once inside, you can ask questions:
# >>> What is Kubernetes?
# >>> Create a bash script for backup
# >>> Explain container concept
```

## 🛠️ Advanced Usage

### Run specific models
```bash
# Models with different sizes
ollama run llama3.2:3b      # Smarter, slower
ollama run llama3.2:1b     # Very fast, less intelligent

# Specialized models
ollama run codellama       # For code generation
ollama run mathstral       # For mathematics
ollama run dolphin3 # No imposed alignment: you choose the system prompt
```

### REST API
```bash
# Start API server
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags
```

```python
# Python usage example
import requests

response = requests.post('http://localhost:11434/api/generate',
    json={
        'model': 'llama3.2',
        'prompt': 'Explain Docker in 3 lines',
        'stream': False
    })

print(response.json()['response'])
```

### Model Management
```bash
# List installed models
ollama list

# View detailed information
ollama show llama3.2

# Remove a model
ollama rm llama3.2

# Copy a model with new name
ollama cp llama3.2 my-custom-model

# Create custom model
echo 'FROM llama3.2
PARAMETER temperature 0.8
PARAMETER top_p 0.9' > Modelfile

ollama create my-model -f Modelfile
```

## ⚙️ Configuration and Optimization

### Environment Variables
```bash
# Models directory
export OLLAMA_MODELS=/opt/ollama/models

# Custom port
# The API has no authentication: with 0.0.0.0 anyone who reaches the port can use it.
# Restrict access in the firewall.
export OLLAMA_HOST=0.0.0.0:8080
```

## 🔧 DevOps Integration

### In Docker
```dockerfile
FROM ollama/ollama:latest

# Pre-download models
RUN ollama serve & sleep 5 && \
    ollama pull llama3.2 && \
    ollama pull codellama:7b

EXPOSE 11434
CMD ["serve"]
```

### In Kubernetes
```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: ollama
spec:
  replicas: 1
  selector:
    matchLabels:
      app: ollama
  template:
    metadata:
      labels:
        app: ollama
    spec:
      containers:
      - name: ollama
        image: ollama/ollama:latest
        ports:
        - containerPort: 11434
        resources:
          requests:
            memory: "4Gi"
            cpu: "2"
          limits:
            memory: "8Gi"
            cpu: "4"
        volumeMounts:
        - name: models
          mountPath: /root/.ollama/models
      volumes:
      - name: models
        persistentVolumeClaim:
          claimName: ollama-models-pvc
```

### Automation Scripts
```bash
#!/bin/bash
# setup_ollama.sh

# Install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Start service
sudo systemctl enable ollama
sudo systemctl start ollama

# Wait for ready
sleep 10

# Download essential models
ollama pull llama3.2
ollama pull codellama:7b
ollama pull mistral:7b

echo "Ollama configured with basic models"
```

## 📊 Monitoring and Troubleshooting

### View logs
```bash
# Service logs
journalctl -u ollama -f

# Ollama logs
tail -f ~/.ollama/logs/server.log
```

### Common issues
```bash
# If it doesn't start
sudo systemctl status ollama
ps aux | grep ollama

# If it doesn't respond
curl http://localhost:11434/api/tags

# Free GPU memory
ollama stop llama3.2
```

### Performance metrics
```bash
# View GPU usage
nvidia-smi

# View processes
ps aux --sort=-%mem | head

# Continuous monitoring
watch -n 1 nvidia-smi
```

## 🎯 DevOps Use Cases

### 1. Log analysis
```bash
# Analyze application logs
cat app.log | ollama run llama3.2 "Analyze these logs and find errors:"

# Kubernetes troubleshooting
kubectl logs pod-name | ollama run llama3.2 "Explain these K8s errors:"
```

### 2. Code generation
```bash
# Automation scripts
ollama run codellama "Create a bash script for PostgreSQL backup"

# IaC configurations
ollama run llama3.2 "Generate Terraform configuration for an EKS cluster"
```

### 3. Documentation
```bash
# Create README
ollama run llama3.2 "Create a README.md for a user REST API"

# Document code
ollama run codellama "Document this Python function:"
```

## References

- [Official Documentation](https://github.com/ollama/ollama)
- [Available Models](https://ollama.com/library)
- [API Reference](https://docs.ollama.com/api)
- [Discord Community](https://discord.gg/ollama)
- [Introduction to Large Language Models (LLMs)](llms_fundamentals.md)
