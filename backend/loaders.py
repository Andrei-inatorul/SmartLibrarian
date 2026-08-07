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


def load_banned_terms(file_path: str = "banned_words.txt") -> tuple[set[str], list[str]]:
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")

    single_terms: set[str] = set()
    phrases: list[str] = []

    for line in path.read_text(encoding="utf-8").splitlines():
        term = line.strip().lower()
        if not term:
            continue

        if " " not in term and term.isalnum():
            single_terms.add(term)
        else:
            phrases.append(term)

    return single_terms, phrases


def _replace_case_insensitive(text: str, target: str, replacement: str) -> tuple[str, bool]:
    if not target:
        return text, False

    lower_text = text.lower()
    lower_target = target.lower()
    start = 0
    replaced = False
    parts: list[str] = []

    while True:
        match_index = lower_text.find(lower_target, start)
        if match_index == -1:
            parts.append(text[start:])
            break

        parts.append(text[start:match_index])
        parts.append(replacement)
        start = match_index + len(target)
        replaced = True

    return "".join(parts), replaced


def redact_banned_terms(
    text: str,
    banned_single_terms: set[str],
    banned_phrases: list[str],
    replacement: str = "****",
) -> tuple[str, bool]:
    redacted_text = text
    found_blocked = False

    # Replace phrase entries first so they cannot leak through token-level checks.
    for phrase in banned_phrases:
        redacted_text, replaced = _replace_case_insensitive(redacted_text, phrase, replacement)
        if replaced:
            found_blocked = True

    output: list[str] = []
    current_word: list[str] = []

    def flush_word() -> None:
        nonlocal found_blocked
        if not current_word:
            return

        word = "".join(current_word)
        if word.lower() in banned_single_terms:
            output.append(replacement)
            found_blocked = True
        else:
            output.append(word)
        current_word.clear()

    for char in redacted_text:
        if char.isalnum() or char == "_":
            current_word.append(char)
        else:
            flush_word()
            output.append(char)

    flush_word()
    return "".join(output), found_blocked


