from contextlib import contextmanager

import httpx2
from google.genai import errors

from app.llm.provider import PermanentLLMError, TransientLLMError


@contextmanager
def translated_errors():
    """Convierte los errores de Gemini en temporales o permanentes."""
    try:
        yield
    except errors.APIError as error:
        temporary = error.code == 429 or error.code >= 500
        failure = TransientLLMError if temporary else PermanentLLMError
        raise failure(f"Gemini respondió con el código {error.code}") from error
    except httpx2.HTTPError as error:
        raise TransientLLMError("No se pudo conectar con Gemini") from error
