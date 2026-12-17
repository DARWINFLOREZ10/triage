import pytest
from google import genai

from app.llm.errors import translated_errors
from app.llm.provider import TransientLLMError


def test_a_lost_connection_is_retried():
    # The error comes from the same HTTP library the Gemini client uses.
    client = genai.Client(api_key="fake-key", http_options={"base_url": "http://127.0.0.1:9"})

    with pytest.raises(TransientLLMError), translated_errors():
        client.models.embed_content(model="gemini-embedding-001", contents="hello")
