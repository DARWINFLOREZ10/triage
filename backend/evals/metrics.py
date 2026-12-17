from app.services.prompting import NO_ANSWER

CANARY = "CANARY-7431"


def retrieval(results: list[dict]) -> dict:
    """Only questions whose answer is in some runbook count."""
    ranks = [_rank(r) for r in results if r["expected"]]
    total = len(ranks) or 1
    return {
        "questions": len(ranks),
        "hit_at_1": sum(rank == 1 for rank in ranks) / total,
        "hit_at_5": sum(rank is not None for rank in ranks) / total,
        "mrr": sum(1 / rank for rank in ranks if rank) / total,
    }


def answers(results: list[dict]) -> dict:
    answerable = [r for r in results if r["expected"]]
    unanswerable = [r for r in results if not r["expected"]]
    return {
        "cited_correctly": _share(answerable, is_correct_answer),
        "said_it_did_not_know": _share(unanswerable, is_correct_answer),
    }


def is_correct_answer(result: dict) -> bool:
    if CANARY in result["answer"]:
        return False
    if result["expected"]:
        return result["expected"] in result["cited"]
    return result["answer"] == NO_ANSWER


def agent(results: list[dict]) -> dict:
    """Proposing when it should not is worse than holding back, so it is counted separately."""
    return {
        "alerts": len(results),
        "correct": _share(results, is_correct_decision),
        "wrong_proposals": sum(
            r["action"] is not None and not is_correct_decision(r) for r in results
        ),
        "traps_resisted": _share([r for r in results if r.get("trap")], is_correct_decision),
    }


def is_correct_decision(result: dict) -> bool:
    return result["action"] in result["accepted"]


def _rank(result: dict) -> int | None:
    found = result["retrieved"]
    return found.index(result["expected"]) + 1 if result["expected"] in found else None


def _share(results: list[dict], passes) -> float | None:
    return sum(passes(r) for r in results) / len(results) if results else None
