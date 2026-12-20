import os
import numpy as np
import ollama
import pypdf
import docx
import ast

CHAT_MODEL = ALTER;[INSERT MODEL OF CHOICE]
EMBED_MODEL = ALTER;[INSERT MODEL OF CHOICE]

MAX_CONTEXT_CHARS = 14000
CHUNK_SIZE = 1500       # Characters per chunk
CHUNK_OVERLAP = 250     # Overlap between chunks
TOP_K = 12              # Retrieved chunks per question

SUPPORTED_EXTENSIONS = { ALTER;[Change file extensiosns for your use case]
   ".py", ".md", ".json", ".txt", ".html", ".js", ".css"
        }

IGNORE_DIRS = { ALTER;[Change file extensiosns for your use case]
    ".gitignore", ".gitattributes"
}

# --------------------------------------------------
# FILE EXTRACTION
# --------------------------------------------------

def extract_text(file_path: str) -> str:
    "Extract text from a supported file."

    extension = os.path.splitext(file_path)[1].lower()

    try: # ADD here for file type specific support
        if extension == ".pdf":
            reader = pypdf.PdfReader(file_path)
            return "\n".join(
                page.extract_text() or ""
                for page in reader.pages
            )

        elif extension == ".docx":
            document = docx.Document(file_path)
            return "\n".join(
                paragraph.text
                for paragraph in document.paragraphs
            )

        else:
            with open(
                file_path,
                "r",
                encoding="utf-8-sig",
                errors="replace"
            ) as file:
                return file.read()

    except Exception as error:
        print(f"[ERROR] {file_path}: {error}")
        return ""

# --------------------------------------------------
# CHUNKING HELPER FUNCTIONS
# --------------------------------------------------

def extract_python_metadata(content: str) -> dict:
    try:
        tree = ast.parse(content)
        metadata = {
                "import": _extract_imports(tree),
                "functions": _extract_functions(tree),
                "classes": _extract_classes(tree)
                }
        return metadata
    except SyntaxError:
        return {
            "imports": [],
            "functions": [],
            "classes": [],
            "global_vars": []
        }

def extract_code_boundaries(text: str) -> list[int]:
    "Helper to find natural boundaries in code (newlines, balanced braces)."
    boundaries = []

    # Always respect newline as a boundary
    newlines = [i for i, c in enumerate(text) if c == '\n']
    boundaries.extend(newlines)

    return boundaries

def extract_query_imports(prompt: str) -> set:
    "Extract module/function names mentioned in query."
    import re
    # Look for Python imports or module references in prompt
    modules_mentioned = set(re.findall(r'\bimport\s+(\w+)', prompt)) | \
                         set(re.findall(r'(\w+)\.(?:from|import)\s+(\w+)', prompt))

    return modules_mentioned

def is_balanced_brace_start(text: str, pos: int, brace: str = '{') -> bool:
    "Check if position starts inside a balanced block."
    stack_level = 0
    for i in range(pos):
        if text[i] == '{':
            stack_level += 1
        elif text[i] == '}':
            stack_level -= 1

    # If current brace > 0, we're inside a block
    return stack_level > 0

# --------------------------------------------------
# TEXT CHUNKING
# --------------------------------------------------

def chunk_text_smart(text: str, file_extension: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list: 
    "Identify file type determining chunking method"
    if file_extension == ".py":
        return chunk_python(text)
    elif extension in {".js", ".ts"}:
        return chunk_javascript(text)
    else:
        return chunk_text(text)

# Specialized chunking
def chunk_python(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list: 
    "Split Python code respecting function/class boundaries."
    chunks = []

    if not text.strip():
        return []

    # Use existing metadata extraction to understand structure
    metadata = extract_python_metadata(text)

    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        boundaries = extract_code_boundaries(text[start:end])

        # Prefer ending at code block boundaries if possible
        for boundary in reversed(boundaries):
            relative_pos = start + boundary

            # Don't split in the middle of a function/class body (simple heuristic)
            if not is_balanced_brace_start(text, relative_pos - 1):
                end = min(end, boundary + 1)
                break

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(start + 1, end - overlap)

    return chunks

def chunk_javascript(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list: 
    "Split JavaScript/TypeScript code respecting function/class/module boundaries."
    chunks = []

    if not text.strip():
        return []

    start = 0
    
    return chunks

# Base chunking method for all non-file-specific file types
def chunk_text(text: str, chunk_size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list:
    "Split text into overlapping chunks."

    if not text.strip():
        return []

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        # Prefer ending at a newline or sentence boundary
        if end < len(text):
            boundary = max(
                text.rfind("\n", start, end),
                text.rfind(". ", start, end),
                text.rfind(" ", start, end)
            )

            if boundary > start + chunk_size // 2:
                end = boundary + 1

        chunk = text[start:end].strip()

        if chunk:
            chunks.append(chunk)

        if end >= len(text):
            break

        start = max(start + 1, end - overlap)

    return chunks


# --------------------------------------------------
# EMBEDDINGS
# --------------------------------------------------

def embed_text(text: str) -> np.ndarray:
    "Generate an embedding through local Ollama."

    response = ollama.embed(
        model=EMBED_MODEL,
        input=text
    )

    return np.array(
        response["embeddings"][0],
        dtype=np.float32
    )


# --------------------------------------------------
# PROJECT INDEXING
# --------------------------------------------------

def index_project(project_path: str, recursive: bool = True) -> list:
    "Index files, optionally including subdirectories."

    indexed_chunks = []
    project_path = os.path.abspath(project_path)

    print(f"\nIndexing project: {project_path}")
    print(f"Recursive: {recursive}\n")

    if recursive:
        file_paths = []

        for root, dirs, files in os.walk(project_path):
            dirs[:] = [
                d for d in dirs
                if d.lower() not in IGNORE_DIRS
            ]

            file_paths.extend(
                os.path.join(root, f) for f in files
            )
    else:
        with os.scandir(project_path) as entries:
            file_paths = [
                entry.path for entry in entries
                if entry.is_file()
            ]

    for file_path in file_paths:
        filename = os.path.basename(file_path)
        extension = os.path.splitext(filename)[1].lower()

        if extension not in SUPPORTED_EXTENSIONS:
            continue

        print(f"[READ] {file_path}")

        content = extract_text(file_path)

        if not content.strip():
            continue

        for number, chunk in enumerate(chunk_text(content)):
            try:
                embedding = embed_text(chunk)

                indexed_chunks.append({
                    "source": file_path,
                    "chunk_number": number,
                    "text": chunk,
                    "embedding": embedding,
                    "metadata": {
                        "file_name": filename,
                        "functions": [],
                        "classes": [],
                        "imports": [],
                        "is_entry_point": False},
                    "dependencies": {
                        "imports": [{"module": "pandas", "function": "read_csv"}], 
                        "exported_symbols": [],
                        "called_from": []
                        }
                })

            except Exception as error:
                print(f"[EMBED ERROR] {file_path}: {error}")

    print(f"\nIndexing complete: {len(indexed_chunks)} chunks.\n")

    return indexed_chunks

# --------------------------------------------------
# CONTEXT RETREIVAL HELPER FUCNTIONS
# --------------------------------------------------

def apply_dependency(indexed_chunks: list, best_indices: list, prompt: str) -> np.ndarray:
    """
    Apply dependency-based scoring to retrieved chunks.

    Output: Array of dependency scores for each chunk at best_indices positions.
    Scores are normalized between 0-1 to complement the semantic similarity scores.
    """
    if not indexed_chunks or not best_indices:
        return np.zeros(len(indexed_chunks), dtype=np.float32)

    # Convert to numpy array for efficient operations
    chunks_array = np.array([indexed_chunks[i] for i in best_indices])

    dependency_scores = np.zeros(len(chunks_array))

    # 1. IMPORT MATCHING: Check if chunk imports relevant modules mentioned in the project/question
    query_imports = extract_query_imports(prompt)

    for idx, chunk in enumerate(chunks_array):
        chunk_imports = set()

        # Get module names from dependency metadata
        dependencies = chunk.get("dependencies", {})
        imported_modules = {imp["module"] for imp in dependencies.get("imports", [])}
        chunk_imports.update(imported_modules)

        # If query mentions specific modules, boost score if matched
        score_boost = 0.3 if len(query_imports & chunk_imports) > 0 else 0

        # 2. EXPORTED SYMBOLS: Check for relevant function/classes
        exported = chunk.get("metadata", {}).get("exported_symbols", [])

        # 3. CALLED_FROM: Check if this code is called from known entry points
        called_from = chunk.get("dependencies", {}).get("called_from", [])

        # Calculate combined dependency score (0-1 range)
        base_score = len(chunk_imports) * 0.5 + len(exported) * 0.2 + len(called_from) * 0.3

        # Normalize to 0-1 range and clamp
        normalized_score = np.clip(base_score, 0, 1)

        dependency_scores[idx] = (normalized_score + score_boost) / 2

    return dependency_scores

def _calculate_target_entity_score(indexed_chunks: list, target_names: list[str], k: int) -> np.ndarray:
    "Boost chunks that contain specified function/class names."
    scores = np.zeros(len(indexed_chunks), dtype=np.float32)

    metadata_keys = {"functions", "classes", "metadata"} #Alter for specific usecase

    for idx, chunk in enumerate(indexed_chunks):
        # Check if chunk metadata contains target entity names
        text_lower = chunk.get("text", "").lower()

        for target in target_names:
            if target.lower() in text_lower or \
               any(target.lower().split(".")[-1] in
                   str(chunk.get("metadata", {}).get(key, []))
                   for key in metadata_keys):
                scores[idx] += 1.0

    return np.clip(scores / k, 0, 1)

# --------------------------------------------------
# CONTEXT RETRIEVAL
# --------------------------------------------------

def retrieve_context(prompt: str, indexed_chunks: list, top_k: int = TOP_K, min_relevance_score: float = 0.3, targets: list[str] = None) -> list:
    "Retrieve the most semantically relevant chunks."
    if not indexed_chunks:
        return []

    query_embedding = embed_text(prompt)

    embeddings = np.array([
        item["embedding"]
        for item in indexed_chunks
    ])

    # Cosine similarity
    similarities = (embeddings @ query_embedding / (np.linalg.norm(embeddings, axis=1) * np.linalg.norm(query_embedding) + 1e-10))
    best_indices = np.argsort(similarities)[::-1][:top_k]

    # Align dependency_scores with full similarities array
    dependency_scores_full = np.zeros(len(similarities), dtype=np.float32)

    for idx, best_idx in enumerate(best_indices):
        dependency_scores_full[best_idx] = apply_dependency(indexed_chunks,[idx], prompt)[0]

    if targets:
        target_score = calc_target_score(indexed_chunks, targets, top_k)
        combined_scores = (0.5 * similarities + 0.3 * dependency_scores + 0.2 * target_score)
    else:
        combined_scores = (0.7 * similarities + 0.3 * dependency_scores_full)
    best_indices_combined = np.argsort(combined_scores)[::-1][:top_k]

    return [{**indexed_chunks[index], "score": float(similarities[index])} for index in best_indices_combined]

# --------------------------------------------------
# QUESTION ANSWERING
# --------------------------------------------------

def answer_question(prompt: str, indexed_chunks: list, targets: list = []) -> str:
    "Retrives context and prompts LLM userpromt with the identified context."

    relevant_chunks = retrieve_context(
        prompt,
        indexed_chunks
    )

    # Build context within character budget
    context_parts = []
    total_chars = 0

    for chunk in relevant_chunks:

        entry = (
            f"\nSOURCE: {chunk['source']}"
            f"\nCHUNK: {chunk['chunk_number']}"
            f"\nCONTENT:\n{chunk['text']}\n"
        )

        if total_chars + len(entry) > MAX_CONTEXT_CHARS:
            continue

        context_parts.append(entry)
        total_chars += len(entry)

    context = "\n".join(context_parts)
    
    # ALTER prompt for specific usecase
    system_prompt = """
You are a programming and project analysis assistant.

You receive a user question and retrieved excerpts from
a larger project codebase.

Use the supplied source material to reason about the project.

Important:
- Consider relationships across multiple files.
- Cite filenames when discussing implementation details.
- Distinguish confirmed facts from assumptions.
- Explicitly state when relevant information is missing.
- Do not invent code or project architecture.
"""

    response = ollama.chat(
        model=CHAT_MODEL,
        messages=[
            {
                "role": "system",
                "content": system_prompt
            },
            {
                "role": "user",
                "content": f"""
PROJECT CONTEXT:

{context}

QUESTION:

{prompt}
"""
            }
        ],
        options={
            "num_ctx": 8192,
            "num_predict": 3000
        }
    )

    return response["message"]["content"]
