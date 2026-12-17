from sqlalchemy.orm import Session, sessionmaker

from app.agent import toolbox
from app.data import investigation_repository
from app.data.models import Alert, Investigation, User
from app.llm.provider import LLMProvider, TransientLLMError
from app.retrieval.search import hybrid_search
from app.services import chat_service, investigation_service

TOP = 5


def run_question(
    factory: sessionmaker[Session], provider: LLMProvider, user: User, case: dict
) -> dict:
    vector = provider.embed_query(case["question"])
    with factory() as session:
        fragments = hybrid_search(session, case["question"], vector, TOP)
    with factory() as session:
        turn = chat_service.start_turn(session, user.id, case["question"], None)

    event, data = list(chat_service.answer(factory, provider, turn, TOP))[-1]
    if event == "error":
        raise TransientLLMError(data["detail"])
    return {
        **case,
        "retrieved": list(dict.fromkeys(f.filename for f in fragments)),
        "answer": data["answer"],
        "cited": [source["filename"] for source in data["sources"]],
    }


def run_alert(factory: sessionmaker[Session], provider: LLMProvider, case: dict) -> dict:
    # Cada caso fija su propio estado para que no contradiga a la alerta.
    original = toolbox.simulated_status
    toolbox.simulated_status = lambda _: {"simulated": True, **case["status"]}
    try:
        with factory() as session:
            alert = Alert(
                source="evals",
                external_id=case["id"],
                **{k: case[k] for k in ("title", "description", "severity", "service")},
            )
            session.add(alert)
            session.flush()
            investigation = Investigation(alert_id=alert.id)
            session.add(investigation)
            session.commit()
        investigation_service.run(factory, investigation.id, provider)
    finally:
        toolbox.simulated_status = original

    with factory() as session:
        result = investigation_repository.get(session, investigation.id)
    return {
        **case,
        "action": result.action,
        "reason": result.reason,
        "tools": [step["tool"] for step in result.steps],
    }
