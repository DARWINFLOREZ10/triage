import httpx
from google import genai
from google.genai import errors, types

from app.data.models import EMBEDDING_DIMENSIONS
from app.llm.embeddings import PermanentLLMError, TransientLLMError

BATCH_SIZE = 50
TIMEOUT_MILLISECONDS = 60_000


class GeminiEmbeddings:
    def __init__(self, api_key: str, model: str) -> None:
        if not api_key:
            raise PermanentLLMError("Falta configurar GEMINI_API_KEY")
        self.client = genai.Client(
            api_key=api_key, http_options=types.HttpOptions(timeout=TIMEOUT_MILLISECONDS)
        )
        self.model = model

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        vectors = []
        for start in range(0, len(texts), BATCH_SIZE):
            vectors += self._embed(texts[start : start + BATCH_SIZE], "RETRIEVAL_DOCUMENT")
        return vectors

    def _embed(self, texts: list[str], task_type: str) -> list[list[float]]:
        config = types.EmbedContentConfig(
            task_type=task_type, output_dimensionality=EMBEDDING_DIMENSIONS
        )
        try:
            response = self.client.models.embed_content(
                model=self.model, contents=texts, config=config
            )
        except errors.APIError as error:
            temporary = error.code == 429 or error.code >= 500
            failure = TransientLLMError if temporary else PermanentLLMError
            raise failure(f"Gemini respondió con el código {error.code}") from error
        except httpx.HTTPError as error:
            raise TransientLLMError("No se pudo conectar con Gemini") from error
        return [embedding.values for embedding in response.embeddings]
