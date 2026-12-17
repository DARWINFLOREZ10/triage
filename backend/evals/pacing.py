from collections.abc import Callable, Iterator
from time import monotonic, sleep

from app.llm.provider import LLMProvider, TransientLLMError, Usage

SECONDS_BETWEEN_CALLS = 4.5
RETRY_WAITS = (20, 40, 60)


class Pacer:
    """Respeta los límites por minuto de la capa gratuita."""

    def __init__(self) -> None:
        self.last_call = 0.0

    def run[T](self, call: Callable[[int], T]) -> T:
        for attempt, wait in enumerate((*RETRY_WAITS, None)):
            sleep(max(0.0, self.last_call + SECONDS_BETWEEN_CALLS - monotonic()))
            self.last_call = monotonic()
            try:
                return call(attempt)
            except TransientLLMError:
                if wait is None:
                    raise
                sleep(wait)


class PacedProvider:
    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider
        self.pacer = Pacer()
        self.embedding_model = provider.embedding_model
        self.generation_model = provider.generation_model
        self.queries: dict[str, list[float]] = {}

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return self.pacer.run(lambda _: self.provider.embed_documents(texts))

    def embed_query(self, text: str) -> list[float]:
        # La búsqueda y la respuesta comparten el mismo vector.
        if text not in self.queries:
            self.queries[text] = self.pacer.run(lambda _: self.provider.embed_query(text))
        return self.queries[text]

    def stream_answer(self, system: str, prompt: str, usage: Usage) -> Iterator[str]:
        yield from self.pacer.run(
            lambda _: list(self.provider.stream_answer(system, prompt, usage))
        )

    def start_agent(self, system, task, tools):
        return PacedAgent(self.provider.start_agent(system, task, tools), self.pacer)


class PacedAgent:
    def __init__(self, session, pacer: Pacer) -> None:
        self.session = session
        self.pacer = pacer

    def next_calls(self, results: list[dict] | None, usage: Usage):
        # Al reintentar no se repiten los resultados: la sesión ya los guardó.
        return self.pacer.run(
            lambda attempt: self.session.next_calls(results if attempt == 0 else None, usage)
        )
