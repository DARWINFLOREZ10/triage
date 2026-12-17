from collections.abc import Iterator
from contextlib import contextmanager

import httpx
from google import genai
from google.genai import errors, types

from app.data.models import EMBEDDING_DIMENSIONS
from app.llm.provider import PermanentLLMError, TransientLLMError, Usage

BATCH_SIZE = 50
TIMEOUT_MILLISECONDS = 60_000


@contextmanager
def translated_errors():
    try:
        yield
    except errors.APIError as error:
        temporary = error.code == 429 or error.code >= 500
        failure = TransientLLMError if temporary else PermanentLLMError
        raise failure(f"Gemini respondió con el código {error.code}") from error
    except httpx.HTTPError as error:
        raise TransientLLMError("No se pudo conectar con Gemini") from error


class GeminiProvider:
    def __init__(self, api_key: str, embedding_model: str, generation_model: str) -> None:
        if not api_key:
            raise PermanentLLMError("Falta configurar GEMINI_API_KEY")
        self.client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MILLISECONDS)
        )
        self.embedding_model = embedding_model
        self.generation_model = generation_model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), BATCH_SIZE):
            vectors += self._embed(texts[start : start + BATCH_SIZE], "RETRIEVAL_DOCUMENT")
        return vectors

    def embed_query(self, text: str) -> list[float]:
        return self._embed([text], "RETRIEVAL_QUERY")[0]

    def stream_answer(self, system: str, prompt: str, usage: Usage) -> Iterator[str]:
        config = types.GenerateContentConfig(system_instruction=system, temperature=0.2)
        with translated_errors():
            stream = self.client.models.generate_content_stream(
                model=self.generation_model, contents=prompt, config=config
            )
            for part in stream:
                counts = part.usage_metadata
                if counts:
                    usage.input_tokens = counts.prompt_token_count
                    usage.output_tokens = (counts.candidates_token_count or 0) + (
                        counts.thoughts_token_count or 0
                    )
                if part.text:
                    yield part.text

    def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        config = types.EmbedContentConfig(
            task_type=task_type, output_dimensionality=EMBEDDING_DIMENSIONS
        )
        with translated_errors():
            response = self.client.models.embed_content(
                model=self.embedding_model, contents=texts, config=config
            )
        return [embedding.values for embedding in response.embeddings]
