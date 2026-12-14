"""Треугольник recall / работа / память для IVF, PQ и IVF-PQ на наших векторах MiniLM

Запросы: 30 размеченных запросов и 500 псевдо-запросов из названий датасетов (выборка с seed).
recall@10 считается к точному поиску, время к быстрому точному поиску (матрица на вектор + argpartition)
Запуск: python -m finder.ann_eval
"""

import json
import logging
import time
from collections.abc import Callable
from typing import TYPE_CHECKING

import numpy as np

from finder.ann import (
    IvfPq,
    exact_topk,
    flat_search,
    pq_bytes,
    recall_at_k,
    squared_l2,
    stored_bytes,
)
from finder.config import (
    ANN_RERANK,
    IVF_NLIST,
    IVF_NPROBE,
    PQ_K,
    PQ_M,
    RESULTS_DIR,
    SEED,
)

if TYPE_CHECKING:
    from finder.neural import BiEncoder

log = logging.getLogger(__name__)

NPROBES = [1, 2, 4, 8, 16, 32, 64, IVF_NLIST]
SHORTLISTS = [0, 50, 200, 1000]
# развертка (m, k) из лабы 3: память кода против качества
PQ_GRID = [(m, k) for m in (4, 8, 16, 32) for k in (16, 256)]
N_PSEUDO = 500
TOP_K = 10
REPEATS = 3


def query_sets(
    dense: "BiEncoder", titles: list[str], queries: list[dict]
) -> dict[str, np.ndarray]:
    """Эмбеддинги реальных запросов и псевдо-запросов из N_PSEUDO случайных названий"""
    real = np.stack([dense.encode_query(q["text"]) for q in queries])
    rng = np.random.default_rng(SEED)
    picked = rng.choice(len(titles), size=N_PSEUDO, replace=False)
    pseudo_text = [titles[i].replace("-", " ").replace("_", " ") for i in picked]
    return {"real": real, "pseudo": dense.encode(pseudo_text).astype(np.float32)}


def mean_ms[T](fn: Callable[[np.ndarray], T], Q: np.ndarray) -> tuple[list[T], float]:
    """Результаты fn(q) по всем запросам и среднее время в мс (лучшее из REPEATS проходов)"""
    best, out = None, None
    for _ in range(REPEATS):
        start = time.perf_counter()
        out = [fn(q) for q in Q]
        elapsed = (time.perf_counter() - start) * 1000 / len(Q)
        best = elapsed if best is None else min(best, elapsed)
    return out, best


def curve_row(
    key: str,
    value: int,
    found: list[np.ndarray],
    exact: list[np.ndarray],
    elapsed: float,
    scanned: list[int] | None = None,
) -> dict[str, float]:
    """Одна точка кривой recall / работа / время"""
    row = {
        key: value,
        "recall@10": float(
            np.mean([recall_at_k(f, e) for f, e in zip(found, exact, strict=True)])
        ),
        "ms": elapsed,
    }
    if scanned is not None:
        row["scanned"] = float(np.mean(scanned))
    return row


def evaluate_set(
    ann: IvfPq, X: np.ndarray, Q: np.ndarray, nprobes: list[int] = NPROBES
) -> tuple[dict, list[np.ndarray]]:
    """Все кривые для одного набора запросов"""
    exact = [exact_topk(q, X, TOP_K) for q in Q]
    norms = (X**2).sum(axis=1)
    fast, flat_ms = mean_ms(lambda q: flat_search(q, X, norms, TOP_K), Q)
    same = float(np.mean([set(f) == set(e) for f, e in zip(fast, exact, strict=True)]))
    rows = {
        "flat": {
            "recall@10": 1.0,
            "scanned": len(X),
            "ms": flat_ms,
            "same_top10_as_exact": same,
        },
        "ivf": [],
        "ivf_pq": [],
        "pq": [],
    }
    for nprobe in nprobes:
        out, elapsed = mean_ms(lambda q, n=nprobe: ann.search_ivf(q, n, TOP_K), Q)
        rows["ivf"].append(
            curve_row(
                "nprobe",
                nprobe,
                [i for i, _ in out],
                exact,
                elapsed,
                [n for _, n in out],
            )
        )
        out, elapsed = mean_ms(
            lambda q, n=nprobe: ann.search(q, n, ANN_RERANK, TOP_K), Q
        )
        rows["ivf_pq"].append(
            curve_row(
                "nprobe",
                nprobe,
                [i for i, _ in out],
                exact,
                elapsed,
                [n for _, n in out],
            )
        )
    for shortlist in SHORTLISTS:
        out, elapsed = mean_ms(lambda q, s=shortlist: ann.search_pq(q, TOP_K, s), Q)
        rows["pq"].append(curve_row("shortlist", shortlist, out, exact, elapsed))
    return rows, exact


def pq_grid(
    X: np.ndarray,
    sets: dict[str, np.ndarray],
    exact_by_set: dict[str, list[np.ndarray]],
) -> list[dict[str, float]]:
    """Развертка (m, k): размер кода, recall@10 чистого ADC и с точным реранком шортлиста

    stored_bytes это то, что занимает индекс у нас (байт на подвектор), packed это
    теоретический минимум с битовой упаковкой; при k = 256 они совпадают
    """
    rows = []
    for m, k in PQ_GRID:
        start = time.perf_counter()
        index = IvfPq(X, 1, m, k, SEED)
        build_s = time.perf_counter() - start
        row = {
            "m": m,
            "k": k,
            "stored_bytes_per_vector": stored_bytes(m, k),
            "packed_bytes_per_vector": pq_bytes(m, k),
            "compression": X.shape[1] * 4 / stored_bytes(m, k),
            "build_s": build_s,
        }
        for name, Q in sets.items():
            exact = exact_by_set[name]
            for shortlist in (0, ANN_RERANK):
                found = [index.search_pq(q, TOP_K, shortlist) for q in Q]
                row[f"{name} recall@10 shortlist {shortlist}"] = float(
                    np.mean(
                        [recall_at_k(f, e) for f, e in zip(found, exact, strict=True)]
                    )
                )
        rows.append(row)
        log.info("PQ m %2d k %3d: %s", m, k, {k_: round(v, 3) for k_, v in row.items()})
    return rows


def boundary_failure(
    ann: IvfPq,
    X: np.ndarray,
    Q: np.ndarray,
    queries: list[dict],
    exact: list[np.ndarray],
    docs: list[dict],
) -> dict:
    """Пример провала на границе ячеек: документ из точного топ-10 лежит в ячейке,
    которую nprobe = IVF_NPROBE не просматривает"""
    worst = None
    for qi, q in enumerate(Q):
        cell_order = exact_topk(q, ann.centroids, ann.nlist).tolist()
        for rank, doc in enumerate(exact[qi].tolist(), 1):
            cell = int(ann.assignment[doc])
            cell_rank = cell_order.index(cell) + 1
            if cell_rank > IVF_NPROBE and (
                worst is None or cell_rank > worst["cell_rank"]
            ):
                own = float(squared_l2(X[doc], ann.centroids[cell : cell + 1])[0])
                probed = float(
                    squared_l2(q, ann.centroids[cell_order[IVF_NPROBE - 1]][None])[0]
                )
                worst = {
                    "query_id": queries[qi]["query_id"],
                    "query": queries[qi]["text"],
                    "doc_id": docs[doc]["doc_id"],
                    "exact_rank": rank,
                    "cell_rank": cell_rank,
                    "nprobe": IVF_NPROBE,
                    "doc_to_own_centroid_l2sq": own,
                    "query_to_last_probed_centroid_l2sq": probed,
                    "query_to_doc_cell_centroid_l2sq": float(
                        squared_l2(q, ann.centroids[cell : cell + 1])[0]
                    ),
                    "query_to_doc_l2sq": float(squared_l2(q, X[doc : doc + 1])[0]),
                }
    n_missed = sum(
        1
        for qi, q in enumerate(Q)
        for doc in exact[qi].tolist()
        if exact_topk(q, ann.centroids, ann.nlist)
        .tolist()
        .index(int(ann.assignment[doc]))
        >= IVF_NPROBE
    )
    return {"worst": worst, "missed_by_cells": n_missed, "total": len(Q) * TOP_K}


def main() -> None:
    from finder.engine import Engine
    from finder.runs import load_queries

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    engine = Engine(with_alt=False, with_ablation_index=False)
    queries = load_queries()
    sets = query_sets(engine.dense, [d["title"] for d in engine.docs], queries)
    ann, X = engine.ann, engine.dense.doc_embs
    cells = engine.ann_cells()
    evaluated = {name: evaluate_set(ann, X, Q) for name, Q in sets.items()}
    exact_by_set = {name: ex for name, (_, ex) in evaluated.items()}
    result = {
        "params": {
            "nlist": IVF_NLIST,
            "nprobe": IVF_NPROBE,
            "pq_m": PQ_M,
            "pq_k": PQ_K,
            "shortlist": ANN_RERANK,
            "n_docs": len(X),
            "dim": X.shape[1],
        },
        "memory_bytes": ann.memory(),
        "cells": {
            "min": int(cells.min()),
            "max": int(cells.max()),
            "mean": float(cells.mean()),
            "empty": int((cells == 0).sum()),
        },
        "ivf_inertia": ann.ivf_inertia,
        "build_ms": engine.build_ms,
        "sets": {name: rows for name, (rows, _) in evaluated.items()},
        "pq_grid": pq_grid(X, sets, exact_by_set),
        "boundary": boundary_failure(
            ann, X, sets["real"], queries, exact_by_set["real"], engine.docs
        ),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "ann.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    for name, rows in result["sets"].items():
        log.info("== %s, flat %.2f мс", name, rows["flat"]["ms"])
        for r in rows["ivf_pq"]:
            log.info(
                "IVF-PQ nprobe %3d recall@10 %.3f scanned %6.0f %.2f мс",
                r["nprobe"],
                r["recall@10"],
                r["scanned"],
                r["ms"],
            )
    log.info("граница ячеек: %s", result["boundary"])
    log.info("память: %s", result["memory_bytes"])


if __name__ == "__main__":
    main()
