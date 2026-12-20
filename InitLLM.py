import sys
from project_context import index_project, answer_question

PROJECT_PATH = #FILL IN PATH to folder or root folder

def embed(recursive: bool = False):
    project = index_project(PROJECT_PATH, recursive)

    while True:
        prompt = input("\nQuestion (or 'exit'): ")

        if prompt.lower() == "exit":
            break

        question, targets = parse_target_entities(prompt)

        answer = answer_question(question, project, targets)
        print("\n" + answer)

def parse_target_entities(prompt: str) -> tuple[str | None, list[str]]:
    "Extract target function/class names from prompt using | separator."
    if '|' not in prompt:
        return prompt, []

    # Split by first occurrence of ' | ' or similar pattern
    parts = prompt.split('|', 1)
    text_part = parts[0].strip()

    # Extract targets - comma-separated list after the pipe
    target_str = parts[1] if len(parts) > 1 else ''
    targets = [t.strip().strip("'\"") for t in target_str.split(',') if t.strip()]

    return text_part, targets

if __name__ == "__main__":
    recursive = (
        len(sys.argv) > 1
        and sys.argv[1].lower() in ("true", "1", "yes")
    )

    embed(recursive)
