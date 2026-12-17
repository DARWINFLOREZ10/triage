from dataclasses import dataclass
from uuid import UUID

from sqlalchemy.orm import Session

from app.data import search_repository
from app.retrieval.fusion import reciprocal_rank_fusion

CANDIDATES_PER_METHOD = 20


@dataclass(frozen=True)
class Fragment:
    number: int
    document_id: UUID
    filename: str
    text: str


def hybrid_search(session: Session, query: str, vector: list[float], limit: int) -> list[Fragment]:
    rankings, found = [], {}
    for results in (
        search_repository.by_meaning(session, vector, CANDIDATES_PER_METHOD),
        search_repository.by_words(session, query, CANDIDATES_PER_METHOD),
    ):
        rankings.append([chunk.id for chunk, _ in results])
        found.update({chunk.id: (chunk, filename) for chunk, filename in results})

    best = reciprocal_rank_fusion(rankings)[:limit]
    return [
        Fragment(number, found[key][0].document_id, found[key][1], found[key][0].text)
        for number, key in enumerate(best, start=1)
    ]
