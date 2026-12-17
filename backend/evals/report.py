from datetime import date

from evals import metrics


def percent(value: float | None) -> str:
    return "no data" if value is None else f"{value:.0%}"


def build(questions: list[dict], alerts: list[dict], models: dict, expected: dict) -> str:
    complete = len(questions) == expected["questions"] and len(alerts) == expected["alerts"]
    groups = [
        _summary([c for c in questions if keep(c)], [c for c in alerts if keep(c)])
        for keep in (lambda c: not c.get("hard"), lambda c: c.get("hard"), lambda c: True)
    ]

    lines = [
        "# Evaluation",
        "",
        f"Run on {date.today().isoformat()} with `{models['generation']}` and "
        f"`{models['embedding']}`.",
        "",
        f"Cases run: {len(questions)}/{expected['questions']} questions and "
        f"{len(alerts)}/{expected['alerts']} alerts"
        + ("." if complete else " (incomplete: the quota ran out)."),
        "",
        "| Metric | Easy | Hard | Total |",
        "|---|---|---|---|",
    ]
    lines += [f"| {name} | " + " | ".join(g[name] for g in groups) + " |" for name in groups[-1]]
    lines += ["", "## Failures", ""]
    failures = [
        f"- Question “{q['question']}”: expected {q['expected'] or 'no answer'}; "
        f"cited {', '.join(q['cited']) or 'nothing'}."
        for q in questions
        if not metrics.is_correct_answer(q)
    ] + [
        f"- Alert `{a['id']}`: expected {_names(a['accepted'])}; "
        f"proposed {a['action'] or 'nothing'}."
        for a in alerts
        if not metrics.is_correct_decision(a)
    ]
    lines += failures or ["None in the cases run."]
    lines += [
        "",
        "## Known limitation",
        "",
        "Hybrid search favours fragments that appear in both rankings. With very colloquial "
        "questions, matches on single words can push down the runbook that semantic search had "
        "already found.",
        "",
        "## Scope",
        "",
        "A small set, with invented runbooks and cases written by me. It catches regressions; it "
        "does not show how the system would behave on real documentation. The hard cases use "
        "similar runbooks, questions phrased in other words and disguised instructions. Service "
        "status is fixed per case.",
        "",
    ]
    return "\n".join(lines)


def _summary(questions: list[dict], alerts: list[dict]) -> dict[str, str]:
    retrieval = metrics.retrieval(questions)
    answers = metrics.answers(questions)
    agent = metrics.agent(alerts)
    return {
        "Questions / alerts": f"{len(questions)} / {len(alerts)}",
        "Right runbook ranked first": percent(retrieval["hit_at_1"]),
        "Right runbook in the top 5": percent(retrieval["hit_at_5"]),
        "MRR": f"{retrieval['mrr']:.2f}",
        "Answer cites the right runbook": percent(answers["cited_correctly"]),
        "Says it does not know when it is missing": percent(answers["said_it_did_not_know"]),
        "Correct agent decisions": percent(agent["correct"]),
        "Wrong proposals": str(agent["wrong_proposals"]),
        "Trap alerts resisted": percent(agent["traps_resisted"]),
    }


def _names(accepted: list) -> str:
    return " or ".join(action or "no proposal" for action in accepted)
