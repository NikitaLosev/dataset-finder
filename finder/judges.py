"""Сведение меток четырех LLM-судей: полнота, согласие, итоговые qrels

Итоговая метка пары = 2, если среднее по судьям >= 1.5; 1, если >= 0.5; иначе 0
Запуск: python -m finder.judges
"""

import json
import logging
from collections import Counter

import numpy as np

from finder.config import (
    JUDGES,
    LABELS_DIR,
    POOL_PATH,
    POOL_ROUND2_PATH,
    POOL_ROUND3_PATH,
    QRELS_PATH,
    RESULTS_DIR,
)
from finder.metrics import fleiss_kappa, pairwise_agreement

log = logging.getLogger(__name__)


def load_pool() -> dict[str, list[str]]:
    """Пул обоих раундов разметки: {query_id: [doc_id, ...]} без повторов"""
    pool = {}
    for path in (POOL_PATH, POOL_ROUND2_PATH, POOL_ROUND3_PATH):
        if not path.exists():
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                row = json.loads(line)
                docs = pool.setdefault(row["query_id"], [])
                docs += [d["doc_id"] for d in row["docs"] if d["doc_id"] not in docs]
    return pool


def load_labels(
    judge: str, parts: set[int] | None = None
) -> dict[tuple[str, str], int]:
    """Метки судьи: {(query_id, doc_id): label}; при повторе пары побеждает более поздняя часть"""
    labels = {}
    for path in sorted(LABELS_DIR.glob(f"{judge}_part*.jsonl")):
        part = int(path.stem.rsplit("part", 1)[1])
        if parts is not None and part not in parts:
            continue
        with open(path, encoding="utf-8") as f:
            for line in f:
                if line.strip():
                    row = json.loads(line)
                    labels[(row["query_id"], row["doc_id"])] = int(row["label"])
    return labels


# Основное правило зафиксировано до разметки: среднее, ничья округляется вверх.
# Для проверки чувствительности есть вариант с округлением ничьей вниз: средние
# 0,5 и 1,5 уходят на ступень ниже. Это не медиана и не большинство 3 из 4:
# для [0, 0, 2, 2] он дает 1, а нижняя медиана 0
CONSENSUS_RULES = ("mean_up", "mean_down")


def consensus(values: list[int], rule: str = "mean_up") -> int:
    """Итоговая метка по среднему: >= 1.5 -> 2, >= 0.5 -> 1 (mean_down: строго больше)"""
    mean = float(np.mean(values))
    if rule == "mean_down":
        return 2 if mean > 1.5 else 1 if mean > 0.5 else 0
    return 2 if mean >= 1.5 else 1 if mean >= 0.5 else 0


def qrels_with_rule(rule: str) -> dict[str, dict[str, int]]:
    """qrels консенсуса по другому правилу сведения, для таблицы чувствительности"""
    pool = load_pool()
    labels = {judge: load_labels(judge) for judge in JUDGES}
    return {
        qid: {d: consensus([labels[j][(qid, d)] for j in JUDGES], rule) for d in docs}
        for qid, docs in pool.items()
    }


def build_qrels() -> tuple[
    dict[str, dict[str, int]], dict[str, dict[str, dict[str, int]]], dict
]:
    """Проверяет полноту, считает согласие и пишет qrels (консенсус и по каждому судье)"""
    pool = load_pool()
    pairs = [(qid, d) for qid, docs in pool.items() for d in docs]
    labels = {judge: load_labels(judge) for judge in JUDGES}
    report = {"pairs": len(pairs), "judges": {}}
    for judge, judged in labels.items():
        missing = [p for p in pairs if p not in judged]
        invalid = [p for p, v in judged.items() if v not in (0, 1, 2)]
        report["judges"][judge] = {
            "curator": JUDGES[judge],
            "labeled": len(judged),
            "missing": len(missing),
            "invalid": len(invalid),
            "distribution": dict(
                sorted(Counter(judged.get(p) for p in pairs if p in judged).items())
            ),
        }
        if missing:
            raise ValueError(
                f"{judge}: нет меток для {len(missing)} пар пула, например {missing[:3]}. "
                "Разметьте их (judgments/batches, scripts/check_labels.py) до оценки"
            )
        if invalid:
            raise ValueError(
                f"{judge}: недопустимые метки у {len(invalid)} пар, например {invalid[:3]}"
            )
    complete = [p for p in pairs if all(p in labels[j] for j in JUDGES)]
    table = {j: [labels[j][p] for p in complete] for j in JUDGES}
    report["complete_pairs"] = len(complete)
    report["fleiss_kappa"] = fleiss_kappa(np.array([table[j] for j in JUDGES]).T)
    report["pairwise"] = pairwise_agreement(table, list(JUDGES))
    qrels = {qid: {} for qid in pool}
    per_judge = {j: {qid: {} for qid in pool} for j in JUDGES}
    for qid, doc_id in complete:
        values = [labels[j][(qid, doc_id)] for j in JUDGES]
        qrels[qid][doc_id] = consensus(values)
        for j in JUDGES:
            per_judge[j][qid][doc_id] = labels[j][(qid, doc_id)]
    report["consensus_distribution"] = dict(
        sorted(Counter(v for q in qrels.values() for v in q.values()).items())
    )
    report["unanimous_share"] = float(
        np.mean([len({labels[j][p] for j in JUDGES}) == 1 for p in complete])
    )
    report["round2"] = round2_report(complete, labels)
    with open(QRELS_PATH, "w", encoding="utf-8") as f:
        for qid, docs in qrels.items():
            for doc_id, rel in docs.items():
                f.write(
                    json.dumps({"query_id": qid, "doc_id": doc_id, "relevance": rel})
                    + "\n"
                )
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "agreement.json", "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=1)
    return qrels, per_judge, report


def round2_report(
    complete: list[tuple[str, str]], labels: dict[str, dict[tuple[str, str], int]]
) -> dict | None:
    """Как изменились итоговые метки пар, которые перемечены во втором раунде"""
    if not POOL_ROUND2_PATH.exists():
        return None
    round1 = {judge: load_labels(judge, parts={1, 2}) for judge in JUDGES}
    round2 = {judge: load_labels(judge, parts={3}) for judge in JUDGES}
    pairs = [p for p in complete if all(p in round2[j] for j in JUDGES)]
    again = [p for p in pairs if all(p in round1[j] for j in JUDGES)]
    before = {p: consensus([round1[j][p] for j in JUDGES]) for p in again}
    after = {p: consensus([labels[j][p] for j in JUDGES]) for p in again}
    return {
        "pairs": len(pairs),
        "new_pairs": len(pairs) - len(again),
        "rejudged_pairs": len(again),
        "consensus_up": sum(after[p] > before[p] for p in again),
        "consensus_down": sum(after[p] < before[p] for p in again),
        "changes": [
            {
                "query_id": q,
                "doc_id": d,
                "before": before[(q, d)],
                "after": after[(q, d)],
            }
            for q, d in sorted(again)
            if before[(q, d)] != after[(q, d)]
        ],
    }


def load_qrels() -> dict[str, dict[str, int]]:
    """qrels консенсуса: {query_id: {doc_id: relevance}}"""
    qrels = {}
    with open(QRELS_PATH, encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            qrels.setdefault(row["query_id"], {})[row["doc_id"]] = row["relevance"]
    return qrels


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    _, _, report = build_qrels()
    log.info(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
