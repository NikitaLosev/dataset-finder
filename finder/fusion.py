"""Слияние выдач: RRF и convex combination (из ДЗ 2)"""

from collections import defaultdict

from finder.bm25 import top


def rrf_fuse(
    rankings: list[list[tuple[str, float]]], k: int
) -> list[tuple[str, float]]:
    """Сумма 1 / (k + rank) по выдачам, rank с 1"""
    scores = defaultdict(float)
    for ranking in rankings:
        for rank, (doc_id, _) in enumerate(ranking, 1):
            scores[doc_id] += 1 / (k + rank)
    return top(scores, len(scores))


def minmax_norm(scores: dict[str, float]) -> dict[str, float]:
    """Скоры в [0, 1]: (s - min) / (max - min)

    Если все скоры равны (в том числе один документ), каждый получает 1:
    он лучший из найденных этой выдачей и не должен совпасть с ненайденным (0)
    """
    if not scores:
        return {}
    low, high = min(scores.values()), max(scores.values())
    if high == low:
        return dict.fromkeys(scores, 1.0)
    return {doc_id: (score - low) / (high - low) for doc_id, score in scores.items()}


def convex_combine(
    dense: dict[str, float], sparse: dict[str, float], alpha: float
) -> list[tuple[str, float]]:
    """alpha * dense + (1 - alpha) * sparse после min-max по объединению кандидатов, отсутствующий скор = 0"""
    dense, sparse = minmax_norm(dense), minmax_norm(sparse)
    ids = set(dense) | set(sparse)
    combined = {
        d: alpha * dense.get(d, 0.0) + (1 - alpha) * sparse.get(d, 0.0) for d in ids
    }
    return top(combined, len(combined))
