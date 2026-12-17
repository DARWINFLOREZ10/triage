from collections.abc import Iterator
from dataclasses import dataclass
from typing import Protocol


class TransientLLMError(Exception):
    """Fallo temporal: conviene reintentar."""


class PermanentLLMError(Exception):
    """Fallo que no se resuelve reintentando."""


@dataclass
class Usage:
    input_tokens: int | None = None
    output_tokens: int | None = None


class LLMProvider(Protocol):
    embedding_model: str
    generation_model: str

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...

    def stream_answer(self, system: str, prompt: str, usage: Usage) -> Iterator[str]:
        """Entrega el texto por partes y completa `usage` al avanzar."""
        ...
