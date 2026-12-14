"""Многомасштабный эксперимент: BM25 и ANN (IVF-PQ) на 15K, 100K и 500K карточек

Корпус: data/corpus_large.jsonl.gz (python -m finder.ingest_large), первые 15K
совпадают с основным корпусом. Векторы MiniLM, запросы те же 30 размеченных.
Псевдо-запросы тоже из названий датасетов, но выбираются из 500K, то есть это
другой набор, чем в ann_eval: кривые двух корпусов сравнимы по форме, не по точкам.
Разметки на 500K нет, поэтому качество меряем только как recall@10 к точному поиску
Запуск: python -m finder.ann_scale
"""

import gc
import json
import logging
import time

import numpy as np

from finder.ann import IvfPq, exact_topk, flat_search
from finder.ann_eval import REPEATS, TOP_K, curve_row, evaluate_set, mean_ms, query_sets
from finder.bm25 import Bm25, Index
from finder.config import (
    ANN_RERANK,
    BI_ENCODER,
    CORPUS_LARGE_PATH,
    FIRST_STAGE_DEPTH,
    PQ_K,
    PQ_M,
    RESULTS_DIR,
    SCALE_NLIST,
    SCALE_NPROBES,
    SCALE_TRAIN,
    SEED,
)
from finder.engine import load_corpus
from finder.neural import BiEncoder
from finder.runs import load_queries
from finder.text import doc_text, language_rank

log = logging.getLogger(__name__)

SCALE_SIZES = [(15_000, 120), (100_000, 320), (500_000, SCALE_NLIST)]
PROBE_POINTS = (16, 32)
SHORTLIST_PROBES = (16, 32, 64)
ALT_SHORTLIST = 1000


def large_texts() -> tuple[list[str], list[str], list[str]]:
    """Большой корпус -> id, тексты v2 и названия; сами карточки в памяти не держим"""
    docs = load_corpus(CORPUS_LARGE_PATH)
    rank = language_rank(docs)
    doc_ids = [d["doc_id"] for d in docs]
    texts = [doc_text(d, rank, "v2") for d in docs]
    titles = [d["title"] for d in docs]
    return doc_ids, texts, titles


def build_index(X: np.ndarray, nlist: int) -> tuple[IvfPq, float]:
    """Векторы -> IVF-PQ с параметрами масштабного эксперимента и время сборки в секундах"""
    start = time.perf_counter()
    ann = IvfPq(X, nlist, PQ_M, PQ_K, SEED, train_size=min(len(X), SCALE_TRAIN))
    return ann, time.perf_counter() - start


def measure_bm25_scale(
    doc_ids: list[str], texts: list[str], query_texts: list[str]
) -> dict[str, float | int]:
    """Время сборки, оценка памяти постингов и лучшая задержка BM25 для одного масштаба"""
    start = time.perf_counter()
    index = Index(dict(zip(doc_ids, texts, strict=True)))
    bm25 = Bm25(index)
    build_s = time.perf_counter() - start
    mem_bytes = index.memory_bytes()
    best_ms = None
    for _ in range(REPEATS):
        t0 = time.perf_counter()
        for q in query_texts:
            bm25.search(q, FIRST_STAGE_DEPTH)
        elapsed = (time.perf_counter() - t0) * 1000 / len(query_texts)
        best_ms = elapsed if best_ms is None else min(best_ms, elapsed)
    del index, bm25
    gc.collect()
    return {
        "bm25_build_s": build_s,
        "bm25_memory_bytes": mem_bytes,
        "bm25_ms": best_ms,
    }


def measure_ann_points(
    ann: IvfPq, X: np.ndarray, Q_real: np.ndarray
) -> tuple[float, dict[str, dict[str, dict[str, float]]]]:
    """Время flat и recall/время IVF и IVF-PQ на контрольных nprobe"""
    exact = [exact_topk(q, X, TOP_K) for q in Q_real]
    norms = (X**2).sum(axis=1)
    _, flat_ms = mean_ms(lambda q: flat_search(q, X, norms, TOP_K), Q_real)
    points = {"ivf": {}, "ivf_pq": {}}
    for nprobe in PROBE_POINTS:
        out_ivf, ms_ivf = mean_ms(
            lambda q, n=nprobe: ann.search_ivf(q, n, TOP_K), Q_real
        )
        points["ivf"][str(nprobe)] = curve_row(
            "nprobe",
            nprobe,
            [i for i, _ in out_ivf],
            exact,
            ms_ivf,
            [n for _, n in out_ivf],
        )
        out_pq, ms_pq = mean_ms(
            lambda q, n=nprobe: ann.search(q, n, ANN_RERANK, TOP_K), Q_real
        )
        points["ivf_pq"][str(nprobe)] = curve_row(
            "nprobe",
            nprobe,
            [i for i, _ in out_pq],
            exact,
            ms_pq,
            [n for _, n in out_pq],
        )
    return flat_ms, points


def measure_shortlist_1000(
    ann: IvfPq, Q_real: np.ndarray, exact_real: list[np.ndarray]
) -> list[dict[str, float]]:
    """500K IVF-PQ с увеличенным шортлистом 1000: потолок recall снимается"""
    rows = []
    for nprobe in SHORTLIST_PROBES:
        out, elapsed = mean_ms(
            lambda q, n=nprobe: ann.search(q, n, ALT_SHORTLIST, TOP_K), Q_real
        )
        rows.append(
            curve_row(
                "nprobe",
                nprobe,
                [i for i, _ in out],
                exact_real,
                elapsed,
                [n for _, n in out],
            )
        )
    return rows


def scale_entry(
    n_docs: int,
    nlist: int,
    bm25_stats: dict[str, float | int],
    ann: IvfPq,
    ann_build_s: float,
    flat_ms: float,
    points: dict[str, dict[str, dict[str, float]]],
) -> dict:
    """Единая запись таблицы масштабов для одного N"""
    mem = ann.memory()
    return {
        "n_docs": n_docs,
        "nlist": nlist,
        **bm25_stats,
        "ann_build_s": ann_build_s,
        "flat_ms": flat_ms,
        "float32_bytes": mem["float32_vectors"],
        "pq_codes_bytes": mem["pq_codes"],
        "index_total_bytes": mem["index_without_vectors"],
        **points,
    }


def main() -> None:
    """Эмбеддинги, замеры на 15K/100K/500K и полные кривые на 500K -> results/ann_scale.json"""
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    queries = load_queries()
    query_texts = [q["text"] for q in queries]
    doc_ids, texts, titles = large_texts()

    start = time.perf_counter()
    dense = BiEncoder(BI_ENCODER, doc_ids, texts)
    embed_s = time.perf_counter() - start
    X = dense.doc_embs
    log.info("векторы %s за %.0f с", X.shape, embed_s)
    sets_q = query_sets(dense, titles, queries)

    bm25_by_size = {}
    for n_docs, _ in SCALE_SIZES:
        stats = measure_bm25_scale(doc_ids[:n_docs], texts[:n_docs], query_texts)
        bm25_by_size[n_docs] = stats
        log.info(
            "BM25 %6d доков: сборка %.1f с, %.1f МБ постинги, %.2f мс/запрос",
            n_docs,
            stats["bm25_build_s"],
            stats["bm25_memory_bytes"] / 2**20,
            stats["bm25_ms"],
        )
    del texts
    gc.collect()

    scales = []
    full_ann, full_build_s, full_sets, full_shortlist_1000 = None, 0.0, {}, []
    for n_docs, nlist in SCALE_SIZES:
        X_sub = X[:n_docs]
        ann, build_s = build_index(X_sub, nlist)
        log.info("IVF-PQ %6d (nlist=%d) собран за %.1f с", n_docs, nlist, build_s)
        if n_docs == len(X):
            full_ann, full_build_s = ann, build_s
            real_rows, exact_real = evaluate_set(ann, X, sets_q["real"], SCALE_NPROBES)
            pseudo_rows, _ = evaluate_set(ann, X, sets_q["pseudo"], SCALE_NPROBES)
            full_sets = {"real": real_rows, "pseudo": pseudo_rows}
            full_shortlist_1000 = measure_shortlist_1000(
                ann, sets_q["real"], exact_real
            )
            points = {
                key: {
                    str(p): next(r for r in real_rows[key] if r["nprobe"] == p)
                    for p in PROBE_POINTS
                }
                for key in ("ivf", "ivf_pq")
            }
            flat_ms = real_rows["flat"]["ms"]
        else:
            flat_ms, points = measure_ann_points(ann, X_sub, sets_q["real"])
        scales.append(
            scale_entry(
                n_docs, nlist, bm25_by_size[n_docs], ann, build_s, flat_ms, points
            )
        )
        if n_docs != len(X):
            del ann
            gc.collect()

    cells = [len(cell) for cell in full_ann.invlists]
    result = {
        "params": {
            "n_docs": len(X),
            "dim": X.shape[1],
            "nlist": SCALE_NLIST,
            "train_size": SCALE_TRAIN,
            "pq_m": PQ_M,
            "pq_k": PQ_K,
            "shortlist": ANN_RERANK,
        },
        "embed_s": embed_s,
        "build_s": full_build_s,
        "cells": {
            "min": min(cells),
            "max": max(cells),
            "mean": sum(cells) / len(cells),
            "empty": cells.count(0),
        },
        "memory_bytes": full_ann.memory(),
        "scales": scales,
        "ivf_pq_shortlist1000": full_shortlist_1000,
        "sets": full_sets,
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    path = RESULTS_DIR / "ann_scale.json"
    path.write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    for s in scales:
        log.info(
            "scale %6d: BM25 %.2f мс | flat %.2f мс | IVF@16 %.2f мс (r=%.3f) | IVF-PQ@16 %.2f мс (r=%.3f)",
            s["n_docs"],
            s["bm25_ms"],
            s["flat_ms"],
            s["ivf"]["16"]["ms"],
            s["ivf"]["16"]["recall@10"],
            s["ivf_pq"]["16"]["ms"],
            s["ivf_pq"]["16"]["recall@10"],
        )
    log.info("500K shortlist 1000: %s", full_shortlist_1000)


if __name__ == "__main__":
    main()
