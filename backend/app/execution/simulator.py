from app.agent.catalog import DESCRIPTIONS, Action


def execute(action: Action, target: str) -> str:
    """Touches no system: returns what it would have done."""
    return f"Simulado: {DESCRIPTIONS[action].lower()} ({target})"
