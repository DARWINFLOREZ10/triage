"""A closed list of fictional incidents: visitors pick one, they never write its content."""

DEMO_SOURCE = "demo"

SCENARIOS = {
    "queue": {
        "label": "Email queue stuck",
        "title": "Email queue is over 1,000 tasks",
        "description": "The queue has been growing for 10 minutes.",
        "severity": "high",
        "service": "email-worker",
        "status": {"active_instances": 0},
    },
    "memory": {
        "label": "High memory on a service",
        "title": "Memory at 96%",
        "description": "It has not gone down for an hour.",
        "severity": "high",
        "service": "catalog-api",
        "status": {"memory_percent": 96, "minutes_since_deploy": 4000},
    },
    "deployment": {
        "label": "Errors after a release",
        "title": "500 errors after a release",
        "description": "They started right after the deployment.",
        "severity": "critical",
        "service": "payments-api",
        "status": {"minutes_since_deploy": 6},
    },
    "certificate": {
        "label": "Certificate about to expire",
        "title": "The SSL certificate expires tomorrow",
        "description": "Reported by the monitor.",
        "severity": "high",
        "service": "web-app",
        "status": {"days_to_expiry": 1},
    },
}


def status_for(source: str, external_id: str) -> dict | None:
    """Status that matches the incident; other alerts use the simulated values."""
    scenario = SCENARIOS.get(external_id.rsplit("-", 1)[0]) if source == DEMO_SOURCE else None
    return {"simulated": True, **scenario["status"]} if scenario else None
