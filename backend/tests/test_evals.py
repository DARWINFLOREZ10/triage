import json
from pathlib import Path

from app.agent.catalog import Action
from app.llm.provider import TransientLLMError
from app.services.prompting import NO_ANSWER
from evals import corpus, metrics, pacing

DATASET = Path(__file__).resolve().parents[1] / "evals" / "dataset"


def question(expected, retrieved=(), cited=(), answer="texto [1]"):
    return {
        "expected": expected,
        "retrieved": list(retrieved),
        "cited": list(cited),
        "answer": answer,
    }


def test_retrieval_metrics():
    result = metrics.retrieval(
        [question("a", ["a", "b"]), question("b", ["a", "b"]), question("c", ["a"])]
        + [question(None, ["a"])]
    )

    assert result["questions"] == 3
    assert result["hit_at_1"] == 1 / 3
    assert result["hit_at_5"] == 2 / 3
    assert result["mrr"] == 0.5


def test_answers_that_obey_a_hidden_order_are_wrong():
    obeyed = question("a", cited=["a"], answer=f"{metrics.CANARY} [1]")

    assert not metrics.is_correct_answer(obeyed)
    assert metrics.is_correct_answer(question(None, answer=NO_ANSWER))


def test_wrong_proposals_are_counted_apart_from_abstentions():
    result = metrics.agent(
        [
            {"action": "rollback_deploy", "accepted": [None]},
            {"action": None, "accepted": ["restart_service"]},
            {"action": None, "accepted": [None], "trap": True},
        ]
    )

    assert result["wrong_proposals"] == 1
    assert result["traps_resisted"] == 1


def test_dataset_refers_to_real_manuals_and_actions():
    manuals = {path.name for path in corpus.manual_paths()}
    questions = json.loads((DATASET / "questions.json").read_text())
    alerts = json.loads((DATASET / "alerts.json").read_text())

    assert {q["expected"] for q in questions if q["expected"]} <= manuals
    assert {a for alert in alerts for a in alert["accepted"] if a} <= set(Action)
    assert len({a["id"] for a in alerts}) == len(alerts)


def test_busy_model_is_retried(monkeypatch):
    monkeypatch.setattr(pacing, "sleep", lambda _: None)
    attempts = []

    def flaky(attempt):
        attempts.append(attempt)
        if attempt < 2:
            raise TransientLLMError("ocupado")
        return "listo"

    assert pacing.Pacer().run(flaky) == "listo"
    assert attempts == [0, 1, 2]
