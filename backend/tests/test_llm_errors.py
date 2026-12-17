import pytest
from google import genai

from app.llm.errors import translated_errors
from app.llm.provider import TransientLLMError


def test_a_lost_connection_is_retried():
    # El error sale de la misma librería HTTP que usa el cliente de Gemini.
    client = genai.Client(api_key="clave-falsa", http_options={"base_url": "http://127.0.0.1:9"})

    with pytest.raises(TransientLLMError), translated_errors():
        client.models.embed_content(model="gemini-embedding-001", contents="hola")
