from app.core.config import Settings
from app.llm.gemini import GeminiProvider
from app.llm.provider import LLMProvider


def create_provider(settings: Settings) -> LLMProvider:
    return GeminiProvider(
        settings.gemini_api_key.get_secret_value(),
        settings.embedding_model,
        settings.generation_model,
    )
