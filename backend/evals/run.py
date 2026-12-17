"""Uso, desde backend/: python -m evals.run [--fresh]"""

import json
import sys
from hashlib import sha256
from pathlib import Path

from app.core.config import get_settings
from app.llm.factory import create_provider
from app.llm.provider import TransientLLMError
from evals import cases, corpus, metrics, report
from evals.pacing import PacedProvider

EVALS = Path(__file__).resolve().parent
CACHE = EVALS / ".cache.json"
REPORT = EVALS.parents[1] / "docs" / "evals.md"


def load(name: str) -> list[dict]:
    return json.loads((EVALS / "dataset" / name).read_text())


def fingerprint(models: dict) -> str:
    """Si cambian los modelos o los manuales, los resultados guardados dejan de valer."""
    digest = sha256(json.dumps(models).encode())
    app = EVALS.parent / "app"
    # Los resultados tampoco valen si cambia el código que los produce.
    code = sorted(p for folder in ("agent", "retrieval", "services") for p in (app / folder).glob("*.py"))
    for path in (*corpus.manual_paths(), *code):
        digest.update(path.read_bytes())
    return digest.hexdigest()


def key(case: dict) -> str:
    return sha256(json.dumps(case, sort_keys=True).encode()).hexdigest()


def main() -> None:
    settings = get_settings()
    provider = PacedProvider(create_provider(settings))
    models = {"generation": provider.generation_model, "embedding": provider.embedding_model}
    mark = fingerprint(models)
    stored = json.loads(CACHE.read_text()) if CACHE.exists() else {}
    done = stored.get("results", {}) if stored.get("mark") == mark else {}
    if "--fresh" in sys.argv:
        done = {}

    questions, alerts = load("questions.json"), load("alerts.json")
    pending = [c for c in (*questions, *alerts) if key(c) not in done]
    if pending:
        try:
            factory = corpus.prepare_database(settings)
            user = corpus.load_manuals(factory, provider)
            for number, case in enumerate(pending, start=1):
                print(f"{number}/{len(pending)}", case.get("question") or case["id"], flush=True)
                done[key(case)] = (
                    cases.run_question(factory, provider, user, case)
                    if "question" in case
                    else cases.run_alert(factory, provider, case)
                )
                CACHE.write_text(json.dumps({"mark": mark, "results": done}, ensure_ascii=False))
        except TransientLLMError as error:
            print(f"Detenido: {error}. Vuelve a ejecutarlo más tarde para continuar.")

    asked = [done[key(c)] for c in questions if key(c) in done]
    investigated = [done[key(c)] for c in alerts if key(c) in done]
    if not asked and not investigated:
        raise SystemExit("No hay resultados que informar.")
    expected = {"questions": len(questions), "alerts": len(alerts)}
    REPORT.parent.mkdir(exist_ok=True)
    REPORT.write_text(report.build(asked, investigated, models, expected))
    print(metrics.retrieval(asked), metrics.answers(asked), metrics.agent(investigated), sep="\n")
    print("Informe: docs/evals.md")


if __name__ == "__main__":
    main()
