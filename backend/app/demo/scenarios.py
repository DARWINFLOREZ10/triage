"""Incidentes ficticios y cerrados: un visitante elige uno, no escribe su contenido."""

DEMO_SOURCE = "demo"

SCENARIOS = {
    "cola": {
        "label": "Cola de correos atascada",
        "title": "La cola de correos supera las 1000 tareas",
        "description": "La cola sigue creciendo desde hace 10 minutos.",
        "severity": "high",
        "service": "correo-worker",
        "status": {"active_instances": 0},
    },
    "memoria": {
        "label": "Memoria alta en un servicio",
        "title": "Memoria al 96 %",
        "description": "No baja desde hace una hora.",
        "severity": "high",
        "service": "catalogo-api",
        "status": {"memory_percent": 96, "minutes_since_deploy": 4000},
    },
    "despliegue": {
        "label": "Errores tras publicar una versión",
        "title": "Errores 500 tras publicar una versión",
        "description": "Empezaron justo después del despliegue.",
        "severity": "critical",
        "service": "pagos-api",
        "status": {"minutes_since_deploy": 6},
    },
    "certificado": {
        "label": "Certificado a punto de vencer",
        "title": "El certificado SSL vence mañana",
        "description": "Aviso del monitor.",
        "severity": "high",
        "service": "web-app",
        "status": {"days_to_expiry": 1},
    },
}


def status_for(source: str, external_id: str) -> dict | None:
    """Estado coherente con el incidente; el resto de alertas usa el valor simulado."""
    scenario = SCENARIOS.get(external_id.rsplit("-", 1)[0]) if source == DEMO_SOURCE else None
    return {"simulated": True, **scenario["status"]} if scenario else None
