from contextlib import contextmanager

import httpx2
from google.genai import errors

from app.llm.provider import PermanentLLMError, TransientLLMError


@contextmanager
def translated_errors():
    """Turns Gemini errors into temporary or permanent ones."""
    try:
        yield
    except errors.APIError as error:
        temporary = error.code == 429 or error.code >= 500
        failure = TransientLLMError if temporary else PermanentLLMError
        raise failure(f"Gemini answered with status {error.code}") from error
    except httpx2.HTTPError as error:
        raise TransientLLMError("Could not connect to Gemini") from error
