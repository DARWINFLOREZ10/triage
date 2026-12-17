from typing import Protocol


class TransientLLMError(Exception):
    """Fallo temporal: conviene reintentar."""


class PermanentLLMError(Exception):
    """Fallo que no se resuelve reintentando."""


class EmbeddingProvider(Protocol):
    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...
