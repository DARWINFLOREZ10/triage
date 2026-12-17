from collections.abc import Callable
from dataclasses import dataclass, field
from hashlib import sha256

from app.agent.catalog import DESCRIPTIONS, Action
from app.llm.provider import ToolCall, ToolSpec
from app.retrieval.search import Fragment

MAX_TEXT = 500

SearchManuals = Callable[[str], list[Fragment]]


@dataclass(frozen=True)
class Outcome:
    action: Action | None
    reason: str
    sources: list[Fragment] = field(default_factory=list)


def _schema(properties: dict, required: list[str]) -> dict:
    return {"type": "object", "properties": properties, "required": required}


TEXT = {"type": "string"}

TOOLS = [
    ToolSpec(
        "search_manuals",
        "Searches the incident runbooks.",
        _schema({"query": TEXT}, ["query"]),
    ),
    ToolSpec("get_service_status", "Current status of the affected service.", _schema({}, [])),
    ToolSpec("list_recent_alerts", "Earlier alerts from the same service.", _schema({}, [])),
    ToolSpec(
        "propose_action",
        "Finishes by proposing an action backed by the runbooks. "
        + " ".join(f"{action}: {text}." for action, text in DESCRIPTIONS.items()),
        _schema(
            {
                "action": {"type": "string", "enum": [a.value for a in Action]},
                "reason": TEXT,
                "citations": {"type": "array", "items": {"type": "integer"}},
            },
            ["action", "reason", "citations"],
        ),
    ),
    ToolSpec(
        "no_action",
        "Finishes without a proposal because the runbooks do not support any action.",
        _schema({"reason": TEXT}, ["reason"]),
    ),
]


def simulated_status(service: str) -> dict:
    """There are no real servers: the values are made up and stable per service."""
    seed = sha256(service.encode()).digest()
    return {
        "simulated": True,
        "active_instances": seed[0] % 3,
        "cpu_percent": 20 + seed[1] % 75,
        "disk_percent": 30 + seed[2] % 65,
        "minutes_since_deploy": 10 + seed[3],
    }


class Toolbox:
    def __init__(
        self,
        service: str,
        search: SearchManuals,
        recent_alerts: Callable[[], list[dict]],
        status: dict | None = None,
    ) -> None:
        self.status = status
        self.service = service
        self.search = search
        self.recent_alerts = recent_alerts
        self.fragments: list[Fragment] = []
        self.outcome: Outcome | None = None

    def execute(self, call: ToolCall) -> dict:
        handlers = {
            "search_manuals": self._search_manuals,
            "get_service_status": lambda _: self.status or simulated_status(self.service),
            "list_recent_alerts": lambda _: {"alerts": self.recent_alerts()},
            "propose_action": self._propose_action,
            "no_action": self._no_action,
        }
        handler = handlers.get(call.name)
        if handler is None:
            return {"error": "Herramienta desconocida"}
        return handler(call.arguments)

    def _search_manuals(self, arguments: dict) -> dict:
        query = str(arguments.get("query", "")).strip()[:MAX_TEXT]
        if not query:
            return {"error": "The query is missing"}
        results = []
        for fragment in self.search(query):
            number = self._remember(fragment)
            results.append(
                {"number": number, "document": fragment.filename, "text": fragment.text}
            )
        return {"fragments": results}

    def _remember(self, fragment: Fragment) -> int:
        """Numbers each fragment only once across the whole investigation."""
        for known in self.fragments:
            if (known.document_id, known.text) == (fragment.document_id, fragment.text):
                return known.number
        number = len(self.fragments) + 1
        self.fragments.append(
            Fragment(number, fragment.document_id, fragment.filename, fragment.text)
        )
        return number

    def _propose_action(self, arguments: dict) -> dict:
        try:
            action = Action(arguments.get("action"))
        except ValueError:
            return {"error": "That action is not in the allowed list"}
        citations = arguments.get("citations")
        numbers = set(citations) if isinstance(citations, list) else set()
        sources = [f for f in self.fragments if f.number in numbers]
        if not sources:
            return {"error": "Cite at least one fragment returned by search_manuals"}
        reason = str(arguments.get("reason", ""))[:MAX_TEXT]
        self.outcome = Outcome(action, reason, sources)
        return {"accepted": True}

    def _no_action(self, arguments: dict) -> dict:
        self.outcome = Outcome(None, str(arguments.get("reason", ""))[:MAX_TEXT])
        return {"accepted": True}
