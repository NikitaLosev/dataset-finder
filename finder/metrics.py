"""Метрики ранжирования, тесты значимости и согласие разметчиков руками"""

import math
from itertools import combinations

import numpy as np
from scipy import stats

from finder.config import SEED


# region Метрики
def dcg(relevances: list[int]) -> float:
    """Сумма (2^rel - 1) / log2(i + 1) по позициям i = 1, 2, ..."""
    return sum((2**rel - 1) / math.log2(i + 1) for i, rel in enumerate(relevances, 1))


def ndcg_at_k(ranking: list[str], qrel: dict[str, int], k: int = 10) -> float:
    """DCG первых k документов / DCG идеального порядка из qrels"""
    idcg = dcg(sorted(qrel.values(), reverse=True)[:k])
    if idcg == 0:
        return 0.0
    return dcg([qrel.get(doc_id, 0) for doc_id in ranking[:k]]) / idcg


def condense(ranking: list[str], qrel: dict[str, int]) -> list[str]:
    """Сжатый список: только размеченные документы в исходном порядке

    Пул размечен до глубины 10, а MAP смотрит до 100. Без сжатия неразмеченный документ
    считается нерелевантным, и MAP начинает мерить, сколько размеченного попало в выдачу
    (Sakai, 2007: condensed lists)
    """
    return [doc_id for doc_id in ranking if doc_id in qrel]


def average_precision(
    ranking: list[str], qrel: dict[str, int], threshold: int = 1
) -> float:
    """Сумма precision@i на позициях релевантных (rel >= threshold) / число всех релевантных"""
    n_relevant = sum(rel >= threshold for rel in qrel.values())
    if n_relevant == 0:
        return 0.0
    hits, precision_sum = 0, 0.0
    for i, doc_id in enumerate(ranking, 1):
        if qrel.get(doc_id, 0) >= threshold:
            hits += 1
            precision_sum += hits / i
    return precision_sum / n_relevant


def reciprocal_rank(ranking: list[str], qrel: dict[str, int]) -> float:
    """1 / позиция первого релевантного (rel >= 1), 0 если его нет"""
    for i, doc_id in enumerate(ranking, 1):
        if qrel.get(doc_id, 0) >= 1:
            return 1 / i
    return 0.0


def recall_at_k(ranking: list[str], qrel: dict[str, int], k: int) -> float:
    """Доля релевантных (rel >= 1), попавших в первые k"""
    relevant = {d for d, rel in qrel.items() if rel >= 1}
    if not relevant:
        return 0.0
    return len(relevant & set(ranking[:k])) / len(relevant)


def judged_at_k(ranking: list[str], qrel: dict[str, int], k: int = 10) -> float:
    """Доля размеченных документов в первых k (контроль смещения пула)"""
    return sum(doc_id in qrel for doc_id in ranking[:k]) / k


def evaluate_run(
    run: dict[str, list[str]], qrels: dict[str, dict[str, int]]
) -> dict[str, dict[str, float]]:
    """Метрики по каждому запросу: {query_id: {metric: value}}

    MAP и MAP(2) считаются по сжатому списку (только размеченные документы),
    MAP(2) строгий: релевантным считается только метка 2
    """
    rows = {}
    for qid in qrels:
        ranking, qrel = run[qid], qrels[qid]
        condensed = condense(ranking, qrel)
        rows[qid] = {
            "nDCG@10": ndcg_at_k(ranking, qrel),
            "MAP": average_precision(condensed, qrel),
            "MAP(2)": average_precision(condensed, qrel, threshold=2),
            "MRR": reciprocal_rank(condensed, qrel),
            "R@50": recall_at_k(ranking, qrel, 50),
            "judged@10": judged_at_k(ranking, qrel),
        }
    return rows


def mean_metrics(per_query: dict[str, dict[str, float]]) -> dict[str, float]:
    """Средние по запросам"""
    metrics = next(iter(per_query.values())).keys()
    return {m: float(np.mean([row[m] for row in per_query.values()])) for m in metrics}


# endregion


# region Значимость
def randomization_test(
    diff: np.ndarray, n_resamples: int = 10000, seed: int = SEED
) -> float:
    """Парный рандомизационный тест: случайно меняем знаки разниц, p = доля |mean| не меньше наблюдаемой"""
    rng = np.random.default_rng(seed)
    diff = np.asarray(diff)
    observed = abs(diff.mean())
    signs = rng.choice([-1, 1], size=(n_resamples, len(diff)))
    resampled = np.abs((signs * diff).mean(axis=1))
    return float((np.sum(resampled >= observed - 1e-12) + 1) / (n_resamples + 1))


def bootstrap_ci(
    diff: np.ndarray, n_resamples: int = 10000, seed: int = SEED
) -> tuple[float, float]:
    """95% бутстреп-интервал средней разницы по запросам"""
    rng = np.random.default_rng(seed)
    diff = np.asarray(diff)
    means = diff[rng.integers(0, len(diff), size=(n_resamples, len(diff)))].mean(axis=1)
    return float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def paired_test(
    system: list[float] | np.ndarray, baseline: list[float] | np.ndarray
) -> dict[str, float]:
    """Парные тесты: t-test, Wilcoxon (scipy), рандомизационный и бутстреп (руками)"""
    system, baseline = np.asarray(system), np.asarray(baseline)
    diff = system - baseline
    low, high = bootstrap_ci(diff)
    nonzero = diff[diff != 0]
    return {
        "queries": len(diff),
        "mean diff": float(diff.mean()),
        "CI low": low,
        "CI high": high,
        "t-test p": float(stats.ttest_rel(system, baseline).pvalue),
        "Wilcoxon p": float(stats.wilcoxon(nonzero).pvalue) if len(nonzero) else 1.0,
        "randomization p": randomization_test(diff),
        "wins": int((diff > 0).sum()),
        "losses": int((diff < 0).sum()),
        "ties": int((diff == 0).sum()),
    }


def holm(pvalues: list[float]) -> list[float]:
    """Поправка Холма-Бонферрони на множественные сравнения"""
    order = np.argsort(pvalues)
    adjusted = np.empty(len(pvalues))
    running = 0.0
    for rank, i in enumerate(order):
        running = max(running, (len(pvalues) - rank) * pvalues[i])
        adjusted[i] = min(1.0, running)
    return adjusted.tolist()


# endregion


# region Согласие разметчиков
def weighted_kappa(
    a: list[int] | np.ndarray, b: list[int] | np.ndarray, n_classes: int = 3
) -> float:
    """Квадратично взвешенная каппа Коэна для двух разметчиков"""
    a, b = np.asarray(a), np.asarray(b)
    observed = np.zeros((n_classes, n_classes))
    for x, y in zip(a, b, strict=True):
        observed[x, y] += 1
    observed /= observed.sum()
    expected = np.outer(observed.sum(axis=1), observed.sum(axis=0))
    i, j = np.indices((n_classes, n_classes))
    weights = (i - j) ** 2 / (n_classes - 1) ** 2
    denominator = (weights * expected).sum()
    return float(1 - (weights * observed).sum() / denominator) if denominator else 1.0


def fleiss_kappa(labels: np.ndarray, n_classes: int = 3) -> float:
    """Каппа Флейса: labels shape (items, raters)"""
    labels = np.asarray(labels)
    n_items, n_raters = labels.shape
    counts = np.stack([(labels == c).sum(axis=1) for c in range(n_classes)], axis=1)
    p_items = ((counts**2).sum(axis=1) - n_raters) / (n_raters * (n_raters - 1))
    p_bar = p_items.mean()
    p_classes = counts.sum(axis=0) / (n_items * n_raters)
    p_e = (p_classes**2).sum()
    return float((p_bar - p_e) / (1 - p_e)) if p_e < 1 else 1.0


def pairwise_agreement(
    label_table: dict[str, list[int]], judges: list[str]
) -> list[dict]:
    """Матрица взвешенной каппы и доли точных совпадений для всех пар судей"""
    rows = []
    for x, y in combinations(judges, 2):
        a, b = label_table[x], label_table[y]
        rows.append(
            {
                "pair": f"{x} vs {y}",
                "weighted kappa": weighted_kappa(a, b),
                "exact agreement": float(np.mean(np.asarray(a) == np.asarray(b))),
            }
        )
    return rows


def kendall_tau(order_a: list[str], order_b: list[str]) -> float:
    """Тау Кендалла между двумя упорядочиваниями одних и тех же систем"""
    rank_b = {name: i for i, name in enumerate(order_b)}
    return float(
        stats.kendalltau(range(len(order_a)), [rank_b[n] for n in order_a]).statistic
    )


# endregion
