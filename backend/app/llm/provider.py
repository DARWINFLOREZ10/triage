from collections.abc import Iterator
from dataclasses import dataclass
from typing import Any, Protocol


class TransientLLMError(Exception):
    """Fallo temporal: conviene reintentar."""


class PermanentLLMError(Exception):
    """Fallo que no se resuelve reintentando."""


@dataclass
class Usage:
    input_tokens: int | None = None
    output_tokens: int | None = None


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict[str, Any]


@dataclass(frozen=True)
class ToolCall:
    name: str
    arguments: dict[str, Any]
    id: str | None = None


class AgentSession(Protocol):
    def next_calls(self, results: list[dict] | None, usage: Usage) -> list[ToolCall]:
        """Entrega los resultados anteriores y devuelve las herramientas que pide el modelo."""
        ...


class LLMProvider(Protocol):
    embedding_model: str
    generation_model: str

    def embed_documents(self, texts: list[str]) -> list[list[float]]: ...

    def embed_query(self, text: str) -> list[float]: ...

    def stream_answer(self, system: str, prompt: str, usage: Usage) -> Iterator[str]:
        """Entrega el texto por partes y completa `usage` al avanzar."""
        ...

    def start_agent(self, system: str, task: str, tools: list[ToolSpec]) -> AgentSession: ...
