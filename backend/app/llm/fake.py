from app.data.models import EMBEDDING_DIMENSIONS


class FakeEmbeddings:
    """Sustituye al proveedor real en las pruebas, sin red ni costo."""

    def __init__(self, failure: Exception | None = None) -> None:
        self.failure = failure

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        if self.failure:
            raise self.failure
        return [[float(len(text))] + [1.0] * (EMBEDDING_DIMENSIONS - 1) for text in texts]
