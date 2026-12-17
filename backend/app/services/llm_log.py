from collections.abc import Iterator
from contextlib import contextmanager
from time import perf_counter
from uuid import UUID

from sqlalchemy.orm import Session, sessionmaker

from app.data.models import LlmCall
from app.llm.provider import Usage


@contextmanager
def recorded_call(
    session_factory: sessionmaker[Session], operation: str, model: str, user_id: UUID | None
) -> Iterator[Usage]:
    """Records duration, tokens and error of a call, whether it succeeds or not."""
    usage = Usage()
    error = None
    started = perf_counter()
    try:
        yield usage
    except BaseException as failure:
        error = type(failure).__name__
        raise
    finally:
        with session_factory() as session:
            session.add(
                LlmCall(
                    user_id=user_id,
                    operation=operation,
                    model=model,
                    input_tokens=usage.input_tokens,
                    output_tokens=usage.output_tokens,
                    latency_ms=round((perf_counter() - started) * 1000),
                    error=error,
                )
            )
            session.commit()
