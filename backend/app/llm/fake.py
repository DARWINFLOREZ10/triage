from collections.abc import Iterator

from app.data.models import EMBEDDING_DIMENSIONS
from app.llm.provider import ToolCall, ToolSpec, Usage


class FakeProvider:
    """Sustituye al proveedor real en las pruebas, sin red ni costo."""

    embedding_model = "fake-embedding"
    generation_model = "fake-generation"

    def __init__(
        self,
        answer: str = "Reiniciar los workers [1].",
        failure=None,
        script: list[list[ToolCall]] | None = None,
    ) -> None:
        self.script = script or []
        self.tool_results: list[dict] = []
        self.task = ""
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

    def start_agent(self, system: str, task: str, tools: list[ToolSpec]) -> "FakeAgentSession":
        self._check()
        self.task = task
        return FakeAgentSession(self)

    def _check(self) -> None:
        if self.failure:
            raise self.failure

    @staticmethod
    def _vector(text: str) -> list[float]:
        return [float(len(text))] + [1.0] * (EMBEDDING_DIMENSIONS - 1)


class FakeAgentSession:
    def __init__(self, provider: FakeProvider) -> None:
        self.provider = provider
        self.turns = iter(provider.script)

    def next_calls(self, results: list[dict] | None, usage: Usage) -> list[ToolCall]:
        self.provider._check()
        self.provider.tool_results += results or []
        return next(self.turns, [])
