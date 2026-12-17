from app.agent.catalog import DESCRIPTIONS, Action


def execute(action: Action, target: str) -> str:
    """No toca ningún sistema: devuelve lo que habría hecho."""
    return f"Simulado: {DESCRIPTIONS[action].lower()} ({target})"
