import json
from pathlib import Path

def load_text(file_path: str = "rezumate.json") -> str:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    entries = json.loads(path.read_text(encoding="utf-8"))

    sections = [
        f"{entry['title'].strip()}\n{entry['summary'].strip()}"
        for entry in entries
    ]

    return "\n\n".join(sections)


def split_text(
    text: str,
    chunk_size: int = 500,
    chunk_overlap: int = 50,
) -> list[str]:
    if chunk_overlap >= chunk_size:
        raise ValueError("chunk overlap > chunk size")

    chunks = []
    start = 0
    text_len = len(text)

    while start < text_len:
        end = min(start + chunk_size, text_len)

        if end < text_len:
            paragraph_end = text.rfind("\n\n", start, end)
            if paragraph_end > start + chunk_size // 2:
                end = paragraph_end

        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)

        if end >= text_len:
            break

        start = end - chunk_overlap

    return chunks
