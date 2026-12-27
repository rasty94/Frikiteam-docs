---
title: "Automated Technical Content Generation with LLMs"
description: "Documentation automation, blog post generation and technical article summarization using Large Language Models"
tags: ['ai', 'llm', 'automation']
difficulty: intermediate
estimated_time: 66 min
category: Artificial Intelligence
status: published
prerequisites: ["ollama_basics", "chatbots_locales"]
updated: 2026-12-27
last_reviewed: 2026-12-27
---

# Automated Technical Content Generation with LLMs

## Summary

LLMs can automate the creation of technical documentation, generate blog posts and summarize complex articles. This guide covers practical techniques for using local models in enterprise documentation workflows while keeping quality and consistency.

## 🎯 Why Automate Documentation

### Common Documentation Problems

- **Outdated documentation:** Code changes faster than the docs
- **Inconsistent style:** Multiple authors, multiple styles
- **Lack of time:** Developers prefer coding to documenting
- **Language barriers:** Content in a single language limits the audience

### Benefits of LLMs for Documentation

- ✅ **Automatic generation** of docstrings and READMEs
- ✅ **Accurate technical translation** into multiple languages
- ✅ **Automatic summaries** of PRs and changelogs
- ✅ **Consistent style** with custom templates
- ✅ **Continuous updates** with CI/CD integration

## 📝 Use Case 1: API Documentation Generation

### Docstring Automation

````python
import ast
import requests

def generate_docstring(function_code: str, model: str = "gemma3:4b") -> str:
    """
    Generates a professional docstring for a Python function.
    
    Args:
        function_code: Source code of the function
        model: Ollama model to use
        
    Returns:
        Docstring generated in Google Style format
    """
    
    prompt = f"""
You are an expert in Python documentation. Generate a professional Google Style docstring for this function:

```python
{function_code}
```

The docstring must include:
1. Short description (1 line)
2. Detailed description (if needed)
3. Args: with types and descriptions
4. Returns: with type and description
5. Raises: if applicable
6. Examples: sample code

Reply ONLY with the docstring, with no additional explanations.
"""

    response = requests.post("http://localhost:11434/api/generate", json={
        "model": model,
        "options": {"temperature": 0.3},  # Low temperature for consistency
        "stream": False,
        "options": {"temperature": 0.3},  # Low temperature for consistency
    })
    
    if response.status_code == 200:
        return response.json()["response"].strip()
    else:
        raise Exception(f"Error generating docstring: {response.text}")

# Usage example
code = """
def calculate_metrics(data: list, threshold: float = 0.5):
    filtered = [x for x in data if x > threshold]
    avg = sum(filtered) / len(filtered) if filtered else 0
    return {"count": len(filtered), "average": avg}
"""

docstring = generate_docstring(code)
print(docstring)
````

### Expected Result

```python
"""
Calculate metrics for filtered data above a threshold.

Processes a list of numeric values, filters out values below the specified
threshold, and computes aggregated statistics.

Args:
    data (list): List of numeric values to process
    threshold (float, optional): Minimum value to include in calculations.
        Defaults to 0.5.

Returns:
    dict: Dictionary with keys:
        - 'count' (int): Number of values above threshold
        - 'average' (float): Mean of filtered values, or 0 if none

Examples:
    >>> calculate_metrics([0.3, 0.6, 0.8, 0.2], threshold=0.5)
    {'count': 2, 'average': 0.7}
    
    >>> calculate_metrics([0.1, 0.2], threshold=0.5)
    {'count': 0, 'average': 0}
"""
```

### Procesamiento por Lotes

```python
import os
import ast

def document_python_file(filepath: str, output_dir: str = "docs_generated"):
    """Documents all the functions in a Python file."""
    
    with open(filepath, 'r') as f:
        tree = ast.parse(f.read())
    
    os.makedirs(output_dir, exist_ok=True)
    
    documented_functions = []
    
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef):
            # Extract the function code
            function_code = ast.get_source_segment(open(filepath).read(), node)
            
            # Generate the docstring
            docstring = generate_docstring(function_code)
            
            documented_functions.append({
                "name": node.name,
                "docstring": docstring,
                "code": function_code
            })
    
    # Save the documentation as Markdown
    output_file = os.path.join(output_dir, f"{os.path.basename(filepath)}.md")
    with open(output_file, 'w') as f:
        f.write(f"# Documentation: {filepath}\n\n")
        for func in documented_functions:
            f.write(f"## `{func['name']}`\n\n")
            f.write(f"```python\n{func['docstring']}\n```\n\n")
            f.write(f"**Source code:**\n```python\n{func['code']}\n```\n\n")
    
    print(f"✅ Documentation generated: {output_file}")
    return output_file

# Usage
document_python_file("my_module.py")
```

## 📄 Use Case 2: Automatic README Generation

### Template with Variables

```python
from pathlib import Path
import json
import requests

def generate_readme(
    repo_path: str,
    project_name: str = None,
    description: str = None,
    model: str = "gemma3:4b"
) -> str:
    """
    Generates a professional README.md by analyzing the repository.
    
    Args:
        repo_path: Path to the repository
        project_name: Project name (auto-detected if None)
        description: Short description (the LLM writes it if None)
        model: Ollama model to use
    
    Returns:
        Content of the generated README.md
    """
    
    repo = Path(repo_path)
    
    # Auto-detect project information
    if not project_name:
        project_name = repo.name
    
    # Analyze the structure
    files = list(repo.rglob("*.py"))
    has_tests = any("test" in str(f) for f in files)
    has_requirements = (repo / "requirements.txt").exists()
    has_docker = (repo / "Dockerfile").exists()
    
    # Read the main files
    main_files = []
    for file in ["main.py", "app.py", "__init__.py", "setup.py"]:
        filepath = repo / file
        if filepath.exists():
            with open(filepath, 'r') as f:
                main_files.append({"name": file, "content": f.read()[:500]})
    
    # Prompt for the LLM
    prompt = f"""
Generate a professional README.md for this Python project:

**Project:** {project_name}
**Description:** {description or "Analyze the code and write a description"}
**Structure:**
- {len(files)} Python files
- Tests: {"Yes" if has_tests else "No"}
- Docker: {"Yes" if has_docker else "No"}

**Main files:**
{json.dumps(main_files, indent=2)}

Generate a README with these sections:
1. # {project_name} - Title and badges
2. ## Description - What the project does (2-3 paragraphs)
3. ## Features - List of main features
4. ## Requirements - Python version, dependencies
5. ## Installation - Step by step
6. ## Usage - Basic examples
7. ## Development - How to contribute
8. ## License

Use professional Markdown format. Be concise but complete.
"""

    response = requests.post("http://localhost:11434/api/generate", json={
        "model": model,
        "options": {"temperature": 0.3},  # Low temperature for consistency
        "stream": False,
        "options": {"temperature": 0.4},
    })
    
    if response.status_code == 200:
        readme_content = response.json()["response"]
        
        # Save the README
        with open(repo / "README.generated.md", 'w') as f:  # does not overwrite your existing README
            f.write(readme_content)
        
        print(f"✅ Draft in {repo / 'README.generated.md'}")
        return readme_content
    else:
        raise Exception(f"Error: {response.text}")

# Usage
readme = generate_readme(
    "/path/to/my-project",
    description="REST API for user management with JWT authentication"
)
```

## ✍️ Use Case 3: Blog Post Generation

### Complete Pipeline

```python
from datetime import datetime
import frontmatter
import requests

class BlogPostGenerator:
    def __init__(self, model: str = "gemma3:12b"):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
    
    def generate_outline(self, topic: str, audience: str = "developers") -> list:
        """Generates a structured outline for the post."""
        
        prompt = f"""
Create a detailed outline for a technical blog post about: {topic}

Audience: {audience}
Goal: Educational, practical, with code examples

Generate a structure with:
1. Catchy title (H1)
2. Introduction (the problem it solves)
3. 4-5 main sections (H2) with subsections (H3)
4. Conclusions section
5. References/resources

Format: one line per section starting with #, ## or ### according to the level. Nothing else.
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.6},
        })
        
        outline_text = response.json()["response"]
        # Parse the outline into a structure
        return self._parse_outline(outline_text)
    
    def generate_section(self, section_title: str, context: str = "") -> str:
        """Generates content for a specific section."""
        
        prompt = f"""
Write the section "{section_title}" of a technical post.

Article context: {context}

Requirements:
- 300-500 words
- Include code examples where relevant
- Professional but approachable tone
- Markdown format
- Include links to external resources where applicable

Content:
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.7},
        })
        
        return response.json()["response"]
    
    def generate_full_post(
        self,
        topic: str,
        tags: list,
        category: str = "DevOps",
        audience: str = "developers"
    ) -> str:
        """Generates a complete blog post."""
        
        # 1. Generate the outline
        print("📝 Generating outline...")
        outline = self.generate_outline(topic, audience)
        
        # 2. Generate each section
        print("✍️  Generating sections...")
        sections = []
        for item in outline:
            section_content = self.generate_section(
                item["title"],
                context=f"Post about {topic}"
            )
            sections.append({
                "level": item["level"],
                "title": item["title"],
                "content": section_content
            })
        
        # 3. Assemble the full post
        print("🔧 Assembling post...")
        post_content = self._assemble_post(sections)
        
        # 4. Add the frontmatter
        post = frontmatter.Post(post_content)
        post.metadata = {
            "title": outline[0]["title"] if outline else topic,
            "date": datetime.now().strftime("%Y-%m-%d"),
            "tags": tags,
            "category": category,
            "author": "AI Assistant",
            "draft": True  # Review before publishing
        }
        
        # 5. Save
        filename = f"blog_{datetime.now().strftime('%Y%m%d')}_{topic.lower().replace(' ', '_')}.md"
        with open(filename, 'w') as f:
            f.write(frontmatter.dumps(post))
        
        print(f"✅ Post generated: {filename}")
        return filename
    
    def _parse_outline(self, text: str) -> list:
        """Parses the outline text into a structure."""
        # Simplified implementation
        lines = text.strip().split('\n')
        outline = []
        for line in lines:
            if line.startswith('#'):
                level = len(line.split()[0])
                title = line.lstrip('#').strip()
                outline.append({"level": level, "title": title})
        return outline
    
    def _assemble_post(self, sections: list) -> str:
        """Assembles the sections into a full post."""
        content = []
        for section in sections:
            heading = '#' * section["level"]
            content.append(f"{heading} {section['title']}\n\n{section['content']}\n\n")
        return '\n'.join(content)

# Usage
generator = BlogPostGenerator()
post_file = generator.generate_full_post(
    topic="Optimizing Kubernetes in Production",
    tags=["kubernetes", "devops", "performance"],
    category="Infrastructure"
)
```

## 📊 Use Case 4: Technical Article Summarization

### Smart Summaries with Concept Extraction

```python
from datetime import datetime
import requests
from bs4 import BeautifulSoup

class TechnicalSummarizer:
    def __init__(self, model: str = "gemma3:12b"):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
    
    def fetch_article(self, url: str) -> dict:
        """Extracts content from a web article."""
        response = requests.get(url)
        soup = BeautifulSoup(response.content, 'html.parser')
        
        # Extract title and main content
        title = soup.find('h1').get_text() if soup.find('h1') else "Untitled"
        
        # Remove scripts and styles
        for script in soup(["script", "style"]):
            script.decompose()
        
        # Extract text
        text = soup.get_text()
        lines = (line.strip() for line in text.splitlines())
        chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
        text = ' '.join(chunk for chunk in chunks if chunk)
        
        return {"title": title, "content": text[:4000]}  # Limit to 4k chars
    
    def summarize(
        self,
        text: str,
        summary_type: str = "executive",  # executive, technical, bullet_points
        max_length: int = 500
    ) -> str:
        """Generates a summary of the text."""
        
        prompts = {
            "executive": f"""
Summarize this technical article in {max_length} words for non-technical executives.
Focus on: problem, solution, benefits, business impact.

Article:
{text}

Executive summary:
""",
            "technical": f"""
Summarize this technical article in {max_length} words for developers.
Include: key concepts, architecture, implementation, trade-offs.

Article:
{text}

Technical summary:
""",
            "bullet_points": f"""
Extract the key points of this technical article (10 points at most).
Format: bulleted list, concise and actionable.

Article:
{text}

Key points:
"""
        }
        
        prompt = prompts.get(summary_type, prompts["technical"])
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.3},
        })
        
        return response.json()["response"]
    
    def extract_code_examples(self, text: str) -> list:
        """Extracts code snippets from the text."""
        
        prompt = f"""
Identify and extract ALL the code examples in this article.
For each snippet, state:
1. Programming language
2. Purpose/short description
3. The complete code

Text:
{text}

Code examples:
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.2},
        })
        
        return response.json()["response"]
    
    def generate_study_notes(self, url: str) -> dict:
        """Generates complete study notes for an article."""
        
        # 1. Fetch the article
        article = self.fetch_article(url)
        
        # 2. Generate different summaries
        executive = self.summarize(article["content"], "executive", 300)
        technical = self.summarize(article["content"], "technical", 500)
        bullet_points = self.summarize(article["content"], "bullet_points")
        
        # 3. Extract code
        code_examples = self.extract_code_examples(article["content"])
        
        # 4. Assemble the notes
        notes = f"""# {article['title']}

## Executive Summary
{executive}

## Technical Summary
{technical}

## Key Points
{bullet_points}

## Code Examples
{code_examples}

---
*Source:* {url}
*Generated:* {datetime.now().strftime("%Y-%m-%d %H:%M")}
"""
        
        # 5. Save
        filename = f"notes_{datetime.now().strftime('%Y%m%d_%H%M')}.md"
        with open(filename, 'w') as f:
            f.write(notes)
        
        print(f"✅ Notes generated: {filename}")
        
        return {
            "executive": executive,
            "technical": technical,
            "bullet_points": bullet_points,
            "code_examples": code_examples,
            "filename": filename
        }

# Usage
summarizer = TechnicalSummarizer()
notes = summarizer.generate_study_notes("https://blog.example.com/kubernetes-optimization")
```

## 🔄 Use Case 5: Automatic Changelog from Git

### Release Notes Generation

```python
import subprocess
from datetime import datetime
import requests

class ChangelogGenerator:
    def __init__(self, model: str = "gemma3:4b"):
        self.model = model
        self.ollama_url = "http://localhost:11434/api/generate"
    
    def get_commits_since_tag(self, tag: str = None) -> list:
        """Gets the commits since the last tag."""
        
        if not tag:
            # Get the latest tag
            result = subprocess.run(
                ["git", "describe", "--tags", "--abbrev=0"],
                capture_output=True,
                text=True
            )
            tag = result.stdout.strip() if result.returncode == 0 else None
        
        # Get the commits
        cmd = ["git", "log", f"{tag}..HEAD", "--pretty=format:%H|%s|"] if tag else \
              ["git", "log", "--pretty=format:%H|%s|", "-20"]
        
        result = subprocess.run(cmd, capture_output=True, text=True)
        
        commits = []
        for line in result.stdout.split('\n'):
            if '|' in line:
                hash_id, subject, body = line.split('|', 2)
                commits.append({
                    "hash": hash_id[:7],
                    "subject": subject,
                    "body": body.strip()
                })
        
        return commits
    
    def categorize_commits(self, commits: list) -> dict:
        """Categorizes commits by type (feat, fix, docs, etc.)."""
        
        categories = {
            "features": [],
            "fixes": [],
            "docs": [],
            "refactor": [],
            "other": []
        }
        
        for commit in commits:
            subject = commit["subject"].lower()
            if subject.startswith("feat"):
                categories["features"].append(commit)
            elif subject.startswith("fix"):
                categories["fixes"].append(commit)
            elif subject.startswith("docs"):
                categories["docs"].append(commit)
            elif subject.startswith("refactor"):
                categories["refactor"].append(commit)
            else:
                categories["other"].append(commit)
        
        return categories
    
    def generate_changelog(
        self,
        version: str,
        since_tag: str = None,
        output_file: str = "CHANGELOG.generated.md"  # do not use CHANGELOG.md: it gets overwritten
    ) -> str:
        """Generates a professional changelog."""
        
        # 1. Get the commits
        commits = self.get_commits_since_tag(since_tag)
        
        # 2. Categorize
        categorized = self.categorize_commits(commits)
        
        # 3. Generate the description with the LLM
        prompt = f"""
Generate a professional changelog for version {version} based on these commits:

**Features:**
{chr(10).join([f"- {c['subject']}" for c in categorized['features']])}

**Fixes:**
{chr(10).join([f"- {c['subject']}" for c in categorized['fixes']])}

**Docs:**
{chr(10).join([f"- {c['subject']}" for c in categorized['docs']])}

Requirements:
1. Group related changes
2. Use user-friendly (non-technical) language
3. Highlight breaking changes if there are any
4. Markdown format with clear sections

Changelog:
"""
        
        response = requests.post(self.ollama_url, json={
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {"temperature": 0.4},
        })
        
        changelog_content = response.json()["response"]
        
        # 4. Add the header
        full_changelog = f"""# Changelog

## [{version}] - {datetime.now().strftime("%Y-%m-%d")}

{changelog_content}

### Included Commits
{chr(10).join([f"- {c['hash']} - {c['subject']}" for c in commits])}

"""
        
        # 5. Save
        with open(output_file, 'w') as f:
            f.write(full_changelog)
        
        print(f"✅ Changelog generated: {output_file}")
        return full_changelog

# Usage
generator = ChangelogGenerator()
changelog = generator.generate_changelog(
    version="v2.1.0",
    since_tag="v2.0.0"
)
```

## 🔧 CI/CD Integration

### GitHub Actions Workflow

```yaml
name: Auto-generate Documentation

on:
  push:
    branches: [main]
  pull_request:

jobs:
  generate-docs:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0  # git describe needs the history and the tags
      
      - name: Setup Python
        uses: actions/setup-python@v7
        with:
          python-version: '3.11'
      
      - name: Install Ollama
        run: |
          curl -fsSL https://ollama.com/install.sh | sh
          ollama pull gemma3:4b
      
      - name: Install dependencies
        run: pip install requests python-frontmatter beautifulsoup4
      
      # generate_docs.py and generate_changelog.py are your scripts, with the classes above
      - name: Generate API docs
        run: python scripts/generate_docs.py --input src/ --output docs/api/
      
      - name: Generate changelog
        run: python scripts/generate_changelog.py --version ${{ github.ref_name }}
      
      # Uploads the draft for review: nothing reaches main without someone reading it
      - name: Upload draft
        uses: actions/upload-artifact@v7
        with:
          name: docs-draft
          path: |
            docs/
            *.md
```

## ⚠️ Best Practices

### Validating Generated Content

```python
import re
from pathlib import Path
import requests

class ContentValidator:
    def validate_markdown(self, content: str) -> dict:
        """Validates Markdown format."""
        issues = []
        
        # Check headers
        if not re.search(r'^# ', content, re.MULTILINE):
            issues.append("Missing main title (H1)")
        
        # Check for broken links
        links = re.findall(r'\[([^\]]+)\]\(([^\)]+)\)', content)
        for text, url in links:
            if url.startswith('http'):
                try:
                    response = requests.head(url, timeout=5)
                    if response.status_code >= 400:
                        issues.append(f"Broken link: {url}")
                except:
                    issues.append(f"Cannot validate: {url}")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues
        }
    
    def check_code_syntax(self, content: str) -> dict:
        """Validates the syntax of code blocks."""
        code_blocks = re.findall(r'```(\w+)\n(.*?)\n```', content, re.DOTALL)
        issues = []
        
        for lang, code in code_blocks:
            if lang == "python":
                try:
                    compile(code, '<string>', 'exec')
                except SyntaxError as e:
                    issues.append(f"Python syntax error: {e}")
        
        return {
            "valid": len(issues) == 0,
            "issues": issues
        }

# Usage
validator = ContentValidator()
generated_content = Path("README.generated.md").read_text()
validation_result = validator.validate_markdown(generated_content)
if not validation_result["valid"]:
    print("⚠️  Problems found:")
    for issue in validation_result["issues"]:
        print(f"  - {issue}")
```

### Quality Control

- ✅ **Human review** always before publishing
- ✅ **Syntax validation** of generated code
- ✅ **Link checking** to avoid broken ones
- ✅ **Spell checking** with tools such as `aspell`
- ✅ **Tone consistency**, validated with another LLM

## 📊 Metrics and Monitoring

```python
class DocumentationMetrics:
    def __init__(self):
        self.metrics = {
            "documents_generated": 0,
            "total_words": 0,
            "total_cost_saved_hours": 0,
            "errors": 0
        }
    
    def record_generation(self, word_count: int, time_taken: float):
        self.metrics["documents_generated"] += 1
        self.metrics["total_words"] += word_count
        
        # Estimated saving: 500 words/hour is an assumption, adjust it to your case
        hours_saved = word_count / 500
        self.metrics["total_cost_saved_hours"] += hours_saved
    
    def report(self):
        return f"""
📊 Documentation Generation Metrics

Documents generated: {self.metrics['documents_generated']}
Total words: {self.metrics['total_words']:,}
Hours saved: {self.metrics['total_cost_saved_hours']:.1f}h
Errors: {self.metrics['errors']}
"""

metrics = DocumentationMetrics()
```

## References

- [Ollama API Documentation](https://docs.ollama.com/api)
- [MkDocs Material](https://squidfunk.github.io/mkdocs-material/)
- [Sphinx Documentation](https://www.sphinx-doc.org/)
- [Docusaurus](https://docusaurus.io/)
- [Documentation as Code](https://www.writethedocs.org/guide/docs-as-code/)
- [Keep a Changelog](https://keepachangelog.com/)
- [Semantic Versioning](https://semver.org/)
- [Technical Writing Best Practices](https://developers.google.com/tech-writing)

## 📚 Next Steps

After automating documentation, consider:

1. **[Log Analysis](analisis_logs.md)** - AI-assisted troubleshooting
2. **[Prompt Engineering](prompt_engineering.md)** - Techniques for better results
3. **[Fine-tuning](fine_tuning_basico.md)** - Customize models for your domain

---

*Have you automated your documentation with LLMs? Share your experiences and best practices in the comments.*