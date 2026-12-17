CHUNK_SIZE = 1200
CHUNK_OVERLAP = 200


def split_text(text: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    """Divide por párrafos o palabras y repite el final de cada fragmento en el siguiente."""
    chunks = []
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            end = _break_point(text, start + overlap, end)
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = _word_start(text, end - overlap, end)
    return chunks


def _break_point(text: str, earliest: int, latest: int) -> int:
    for separator in ("\n\n", "\n", " "):
        position = text.rfind(separator, earliest + 1, latest)
        if position != -1:
            return position
    return latest


def _word_start(text: str, start: int, limit: int) -> int:
    space = text.find(" ", start, limit)
    return space + 1 if space != -1 else start
