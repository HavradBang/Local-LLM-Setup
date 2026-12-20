#### Local-LLM-Setup
Exsisting solutions where too bloated, so this is a simple bare bones architecture for working with LLMs locally.

# Key Features

- **Multi-format Support** - Read and correlate context across different file formats determining level of correlation based on prompt.
- **Semantic Retrieval** - Context-aware document retrieval using embedding model of choice
- **Target Matching** - Extract specific function/class names and boost relevant chunks. (currently only python specific function besides the general parsing)
- **Dependency-Aware Scoring** - Import/export/called_from analysis for smarter context ranking
- **Local LLM Integration** - Runs models via Ollama (no API keys)
- **Smart Chunking** - 1500 character chunks with 250 overlap at sentence boundaries

---

# Configuration (`project_context.py`)
(search Alter, in project_context for all places where you can specify the functionality for your usecase.)
```python
CHAT_MODEL =          # Local LLM via Ollama
EMBED_MODEL =            # Embedding model for similarity search
MAX_CONTEXT_CHARS = 14000         # Max context window in characters
CHUNK_SIZE = 1500                 # Characters per chunk
CHUNK_OVERLAP = 250               # Overlap between chunks
TOP_K = 12                        # Retrieved chunks per question
```

---

## Getting Started

# Installation Requirements

```bash
pip install ollama pypdf python-docx numpy
```

# Usage

1. **Run the embeddable project analyzer:**
   ```bash
   cd /path/to/project
   python main.py
   ```

2. **Ask questions about your codebase:**
   ```
   How do we store embeddings between sessions | Chunking()

   or simply:
   Explain how the chunking logic works in this project
   ```

3. **Exit:** Type `exit` instead of a prompt.

---

# File Types Supported

```python
SUPPORTED_EXTENSIONS = {
   ".py", ".md", ".json", ".txt", ".SQL",
   ".R", ".html", ".js", ".css", ".odt", ".pdf"
 }
```

---

# Architecture Overview

```
┌─────────────────────────────────────────────────────────┐
│                      project_context.py                  │
│  ┌──────────────┬──────────────┬──────────────────────┐ │
│  │ File Extract │ Chunking     │ Dependency Analysis   │ │
│  └──────────────┴──────────────┴──────────────────────┘ │
│                      ↓                                    │
│  ┌───────────────────────────────────────────────────┐  │
│  │              Embeddings & Indexing                 │  │
│  └───────────────────────────────────────────────────┘  │
│                      ↓                                    │
│  ┌───────────────────────────────────────────────────┐  │
│  │         Context Retrieval (RAG + Target Matching)  │  │
│  └───────────────────────────────────────────────────┘  │
│                      ↓                                    │
│  ┌───────────────────────────────────────────────────┐  │
│  │              Ollama Chat Model (Qwen3.5:9b)       │  │
│  └───────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

---

# Core Modules

| Module | Purpose |
|--------|---------|
| `project_context.py` | Main RAG logic, indexing, embeddings, retrieval |
| `main.py` | Entry point for CLI interaction |

---

# Notes

- ✅ **Runs locally** - No API keys or cloud services required
- ⚠️ **Max context: 14k chars** - Longer contexts may be truncated
- ⚠️ **Dependency analysis** - Metadata extraction for imports/calls not yet fully implemented
- ⚠️ **File read errors** - Some file types may fail silently (check `extract_text` implementation)

---

# 🛑 TODO / Known Limitations

- [ ] Complete dependency analysis scoring functions (`apply_dependency`, `calc_target_score`)
- [ ] Add more extraction methods for specialized formats (.odt, .SQL)
- [ ] Implement error handling for missing dependencies/imports metadata
- [ ] Add support for vector DB persistence (currently in-memory only)

---
