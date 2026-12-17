from collections.abc import Iterator
from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.data import conversation_repository
from app.data.models import Conversation, Message, MessageRole
from app.llm.provider import LLMProvider, PermanentLLMError, TransientLLMError
from app.retrieval.search import Fragment, hybrid_search
from app.services.llm_log import recorded_call
from app.services.prompting import NO_ANSWER, SYSTEM_PROMPT, build_prompt, check_citations

HISTORY_MESSAGES = 6
TITLE_LENGTH = 120
EXCERPT_LENGTH = 300


class ConversationNotFound(Exception):
    pass


@dataclass(frozen=True)
class Turn:
    conversation_id: UUID
    user_id: UUID
    question: str
    history: list[Message]


def start_turn(
    session: Session, user_id: UUID, question: str, conversation_id: UUID | None
) -> Turn:
    if conversation_id is None:
        conversation = Conversation(user_id=user_id, title=question[:TITLE_LENGTH])
        session.add(conversation)
        session.flush()
    else:
        conversation = conversation_repository.get_owned(session, conversation_id, user_id)
        if conversation is None:
            raise ConversationNotFound

    history = conversation_repository.list_messages(session, conversation.id, HISTORY_MESSAGES)
    session.add(Message(conversation_id=conversation.id, role=MessageRole.USER, content=question))
    session.commit()
    return Turn(conversation.id, user_id, question, history)


def answer(
    session_factory: sessionmaker[Session], provider: LLMProvider, turn: Turn, limit: int
) -> Iterator[tuple[str, dict]]:
    """Genera los eventos `token`, `done` o `error` de una respuesta."""
    try:
        fragments = _find_fragments(session_factory, provider, turn, limit)
        if not fragments:
            yield "token", {"text": NO_ANSWER}
            yield "done", _save(session_factory, turn, NO_ANSWER, [])
            return

        parts = []
        prompt = build_prompt(turn.question, fragments, turn.history)
        model = provider.generation_model
        with recorded_call(session_factory, "answer", model, turn.user_id) as usage:
            for part in provider.stream_answer(SYSTEM_PROMPT, prompt, usage):
                parts.append(part)
                yield "token", {"text": part}

        text, cited = check_citations("".join(parts), fragments)
        yield "done", _save(session_factory, turn, text or NO_ANSWER, cited)
    except TransientLLMError:
        yield "error", {"detail": "La IA está ocupada. Intenta de nuevo en un momento."}
    except PermanentLLMError:
        yield "error", {"detail": "La IA no está disponible. Revisa la configuración."}


def _find_fragments(
    session_factory: sessionmaker[Session], provider: LLMProvider, turn: Turn, limit: int
) -> list[Fragment]:
    previous = [m.content for m in turn.history if m.role == MessageRole.USER][-1:]
    # La pregunta anterior da contexto a repreguntas como "¿y si no funciona?".
    query = " ".join([*previous, turn.question])
    with recorded_call(session_factory, "embed_query", provider.embedding_model, turn.user_id):
        vector = provider.embed_query(query)
    with session_factory() as session:
        return hybrid_search(session, query, vector, limit)


def _save(
    session_factory: sessionmaker[Session], turn: Turn, text: str, cited: list[Fragment]
) -> dict:
    sources = [
        {
            "number": f.number,
            "document_id": str(f.document_id),
            "filename": f.filename,
            "excerpt": f.text[:EXCERPT_LENGTH],
        }
        for f in cited
    ]
    with session_factory() as session:
        session.add(
            Message(
                conversation_id=turn.conversation_id,
                role=MessageRole.ASSISTANT,
                content=text,
                sources=sources,
            )
        )
        session.commit()
    return {
        "conversation_id": str(turn.conversation_id),
        "answer": text,
        "sources": sources,
        # Falso cuando la respuesta no se apoya en ningún documento.
        "grounded": bool(sources),
    }
