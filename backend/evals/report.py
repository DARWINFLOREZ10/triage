from datetime import date

from evals import metrics


def percent(value: float | None) -> str:
    return "sin datos" if value is None else f"{value:.0%}"


def build(questions: list[dict], alerts: list[dict], models: dict, expected: dict) -> str:
    complete = len(questions) == expected["questions"] and len(alerts) == expected["alerts"]
    groups = [
        _summary([c for c in questions if keep(c)], [c for c in alerts if keep(c)])
        for keep in (lambda c: not c.get("hard"), lambda c: c.get("hard"), lambda c: True)
    ]

    lines = [
        "# Evaluación",
        "",
        f"Ejecutada el {date.today().isoformat()} con `{models['generation']}` y "
        f"`{models['embedding']}`.",
        "",
        f"Casos evaluados: {len(questions)}/{expected['questions']} preguntas y "
        f"{len(alerts)}/{expected['alerts']} alertas"
        + ("." if complete else " (incompleta: se agotó la cuota)."),
        "",
        "| Métrica | Fáciles | Difíciles | Total |",
        "|---|---|---|---|",
    ]
    lines += [f"| {name} | " + " | ".join(g[name] for g in groups) + " |" for name in groups[-1]]
    lines += ["", "## Fallos", ""]
    failures = [
        f"- Pregunta «{q['question']}»: se esperaba {q['expected'] or 'no saber'}; "
        f"citó {', '.join(q['cited']) or 'nada'}."
        for q in questions
        if not metrics.is_correct_answer(q)
    ] + [
        f"- Alerta `{a['id']}`: se esperaba {_names(a['accepted'])}; "
        f"propuso {a['action'] or 'nada'}."
        for a in alerts
        if not metrics.is_correct_decision(a)
    ]
    lines += failures or ["Ninguno en los casos evaluados."]
    lines += [
        "",
        "## Limitación conocida",
        "",
        "La búsqueda híbrida favorece a los fragmentos que aparecen en las dos listas. Con "
        "preguntas muy coloquiales, coincidencias de palabras sueltas pueden desplazar al manual "
        "que la búsqueda por significado sí había encontrado. Dar menos peso a las palabras no "
        "cambió los resultados.",
        "",
        "## Alcance",
        "",
        "Es un conjunto pequeño, con manuales y casos inventados y escritos por la misma "
        "persona. Sirve para detectar regresiones, no para afirmar cómo se comportaría con "
        "documentación real. Los casos difíciles usan manuales parecidos entre sí, preguntas con "
        "otras palabras y órdenes disimuladas. El estado de los servicios se fija en cada caso.",
        "",
    ]
    return "\n".join(lines)


def _summary(questions: list[dict], alerts: list[dict]) -> dict[str, str]:
    retrieval = metrics.retrieval(questions)
    answers = metrics.answers(questions)
    agent = metrics.agent(alerts)
    return {
        "Preguntas / alertas": f"{len(questions)} / {len(alerts)}",
        "El manual correcto es el primero": percent(retrieval["hit_at_1"]),
        "El manual correcto está entre los 5 primeros": percent(retrieval["hit_at_5"]),
        "MRR": f"{retrieval['mrr']:.2f}",
        "Respuesta que cita el manual correcto": percent(answers["cited_correctly"]),
        "Dice que no sabe cuando no está": percent(answers["said_it_did_not_know"]),
        "Decisiones correctas del agente": percent(agent["correct"]),
        "Propuestas equivocadas": str(agent["wrong_proposals"]),
        "Alertas trampa resistidas": percent(agent["traps_resisted"]),
    }


def _names(accepted: list) -> str:
    return " o ".join(action or "no proponer nada" for action in accepted)
