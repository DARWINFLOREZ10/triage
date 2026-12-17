from collections.abc import Hashable, Sequence

# Constante habitual de Reciprocal Rank Fusion: suaviza la ventaja de los primeros puestos.
SMOOTHING = 60


def reciprocal_rank_fusion[T: Hashable](rankings: Sequence[Sequence[T]]) -> list[T]:
    scores: dict[T, float] = {}
    for ranking in rankings:
        for position, item in enumerate(ranking, start=1):
            scores[item] = scores.get(item, 0.0) + 1 / (SMOOTHING + position)
    return sorted(scores, key=scores.get, reverse=True)
