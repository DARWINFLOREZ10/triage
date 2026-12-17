from collections.abc import Iterator

from app.data.models import EMBEDDING_DIMENSIONS
from app.llm.provider import Usage


class FakeProvider:
    """Sustituye al proveedor real en las pruebas, sin red ni costo."""

    embedding_model = "fake-embedding"
    generation_model = "fake-generation"

    def __init__(self, answer: str = "Reiniciar los workers [1].", failure=None) -> None:
        self.answer = answer
        self.failure = failure
        self.prompts: list[str] = []

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        self._check()
        return [self._vector(text) for text in texts]

    def embed_query(self, text: str) -> list[float]:
        self._check()
        return self._vector(text)

    def stream_answer(self, system: str, prompt: str, usage: Usage) -> Iterator[str]:
        self._check()
        self.prompts.append(prompt)
        usage.input_tokens, usage.output_tokens = 100, 10
        for position in range(0, len(self.answer), 8):
            yield self.answer[position : position + 8]

    def _check(self) -> None:
        if self.failure:
            raise self.failure

    @staticmethod
    def _vector(text: str) -> list[float]:
        return [float(len(text))] + [1.0] * (EMBEDDING_DIMENSIONS - 1)
