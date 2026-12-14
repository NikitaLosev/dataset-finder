"""Поисковый движок: все системы каскада с замером времени по стадиям"""

import gzip
import json
import logging
import time
from collections.abc import Callable
from pathlib import Path

import numpy as np

from finder.ann import IvfPq, load_trained
from finder.bm25 import Bm25, Index, top
from finder.config import (
    ANN_DIR,
    ANN_RERANK,
    BI_ENCODER,
    BI_ENCODER_ALT,
    CONVEX_ALPHA,
    CORPUS_PATH,
    CROSS_ENCODER,
    FIRST_STAGE_DEPTH,
    IVF_NLIST,
    IVF_NPROBE,
    PQ_K,
    PQ_M,
    RERANK_DEPTH,
    RRF_K,
    SEED,
)
from finder.fusion import convex_combine, rrf_fuse
from finder.neural import BiEncoder, Reranker
from finder.text import doc_text, language_rank, tokenize_plain

log = logging.getLogger(__name__)

SYSTEMS = {
    "bm25": "BM25 (свой индекс)",
    "bm25_nostem": "BM25 без стоп-слов и стемминга",
    "dense": "Dense MiniLM, точный поиск",
    "dense_ann": "Dense MiniLM, IVF-PQ",
    "dense_bge": "Dense bge-small, точный поиск",
    "rrf": "Hybrid RRF (BM25 + dense IVF-PQ)",
    "convex": "Hybrid convex 0.5 (BM25 + dense IVF-PQ)",
    "bm25_ce": "BM25 -> cross-encoder",
    "final": "Final: RRF -> cross-encoder",
    "final_exact": "Final на точном dense",
    "final_interp": "Final + RRF с первой стадией",
}


def load_corpus(path: Path = CORPUS_PATH) -> list[dict]:
    """Корпус из jsonl.gz в порядке файла"""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def ms(start: float) -> float:
    """Миллисекунды с момента start"""
    return (time.perf_counter() - start) * 1000


class Engine:
    """Все стадии поиска поверх одного корпуса"""

    def __init__(
        self,
        with_alt: bool = True,
        with_ablation_index: bool = True,
        text_version: str = "v2",
    ) -> None:
        self.text_version = text_version
        self.docs = load_corpus()
        self.by_id = {d["doc_id"]: d for d in self.docs}
        self.doc_ids = [d["doc_id"] for d in self.docs]
        self.language_rank = language_rank(self.docs)
        self.texts = {
            d["doc_id"]: doc_text(d, self.language_rank, text_version)
            for d in self.docs
        }
        text_list = [self.texts[d] for d in self.doc_ids]

        start = time.perf_counter()
        self.index = Index(self.texts)
        self.bm25 = Bm25(self.index)
        self.build_ms = {"bm25": ms(start)}
        if with_ablation_index:
            self.bm25_nostem = Bm25(Index(self.texts, tokenizer=tokenize_plain))

        start = time.perf_counter()
        self.dense = BiEncoder(BI_ENCODER, self.doc_ids, text_list)
        self.build_ms["dense_embeddings"] = ms(start)
        self.dense_alt = (
            BiEncoder(BI_ENCODER_ALT, self.doc_ids, text_list) if with_alt else None
        )

        start = time.perf_counter()
        frozen = ANN_DIR / f"ivfpq_{text_version}.npz"
        trained = load_trained(frozen) if frozen.exists() else None
        self.ann = IvfPq(
            self.dense.doc_embs, IVF_NLIST, PQ_M, PQ_K, SEED, trained=trained
        )
        if trained is None:
            self.ann.save_trained(frozen)
        self.build_ms["ivf_pq"] = ms(start)

        self.reranker = Reranker(CROSS_ENCODER)
        log.info("индексы готовы: %s", {k: round(v) for k, v in self.build_ms.items()})

    def allowed(self, keep: Callable[[str], bool]) -> np.ndarray:
        """Индексы документов, прошедших фильтр по тегам"""
        return np.array(
            [i for i, doc_id in enumerate(self.doc_ids) if keep(doc_id)], dtype=np.int64
        )

    # region Стадии
    def stage_bm25(
        self,
        query: str,
        depth: int = FIRST_STAGE_DEPTH,
        scorer: Bm25 | None = None,
        keep: Callable[[str], bool] | None = None,
    ) -> list[tuple[str, float]]:
        """BM25 топ-depth; keep отбрасывает документы до отбора топа"""
        return (scorer or self.bm25).search(query, depth, keep)

    def stage_dense(
        self,
        query_emb: np.ndarray,
        depth: int = FIRST_STAGE_DEPTH,
        approximate: bool = True,
        keep: Callable[[str], bool] | None = None,
    ) -> list[tuple[str, float]]:
        """Dense топ-depth: IVF-PQ с точным реранком шортлиста или точный перебор

        С фильтром идем точным перебором по разрешенным документам: ячейки IVF
        про теги ничего не знают, и на редком языке в них может не быть ни одного
        подходящего документа
        """
        if keep is not None:
            return self.dense.search(query_emb, depth, self.allowed(keep))
        if not approximate:
            return self.dense.search(query_emb, depth)
        ids, _ = self.ann.search(query_emb, IVF_NPROBE, max(ANN_RERANK, depth), depth)
        cosines = self.dense.doc_embs[ids] @ query_emb
        return [(self.doc_ids[i], float(c)) for i, c in zip(ids, cosines, strict=True)]

    def stage_rerank(
        self,
        query: str,
        ranking: list[tuple[str, float]],
        depth: int = RERANK_DEPTH,
        use_cache: bool = True,
    ) -> list[tuple[str, float]]:
        """Cross-encoder переставляет первые depth, хвост остается в прежнем порядке"""
        head = [doc_id for doc_id, _ in ranking[:depth]]
        logits = self.reranker.score(
            query, head, [self.texts[d] for d in head], use_cache=use_cache
        )
        reranked = top(logits, len(logits))
        return reranked + list(ranking[depth:])

    # endregion

    def search(
        self,
        query: str,
        system: str = "final",
        rerank_depth: int = RERANK_DEPTH,
        rrf_k: int = RRF_K,
        alpha: float = CONVEX_ALPHA,
        keep: Callable[[str], bool] | None = None,
        use_cache: bool = True,
    ) -> tuple[list[tuple[str, float]], dict[str, float]]:
        """Выдача системы и время стадий в мс

        keep: фильтр по тегам из демо. Он применяется внутри первой стадии, до
        отбора топа, слияния и реранка, поэтому редкий тег не остается без выдачи
        """
        depth = FIRST_STAGE_DEPTH
        timings = {}
        start = time.perf_counter()
        if system == "bm25":
            ranking = self.stage_bm25(query, depth, keep=keep)
            timings["bm25"] = ms(start)
            return ranking, timings
        if system == "bm25_nostem":
            ranking = self.stage_bm25(query, depth, self.bm25_nostem, keep)
            timings["bm25"] = ms(start)
            return ranking, timings
        if system == "bm25_ce":
            sparse = self.stage_bm25(query, depth, keep=keep)
            timings["bm25"] = ms(start)
            start = time.perf_counter()
            ranking = self.stage_rerank(
                query, sparse, rerank_depth, use_cache=use_cache
            )
            timings["rerank"] = ms(start)
            return ranking, timings
        if system == "dense_bge":
            emb = self.dense_alt.encode_query(query)
            allowed = self.allowed(keep) if keep is not None else None
            ranking = self.dense_alt.search(emb, depth, allowed)
            timings["dense"] = ms(start)
            return ranking, timings

        emb = self.dense.encode_query(query)
        timings["encode_query"] = ms(start)
        if system in ("dense", "dense_ann"):
            start = time.perf_counter()
            ranking = self.stage_dense(
                emb, depth, approximate=system == "dense_ann", keep=keep
            )
            timings["dense"] = ms(start)
            return ranking, timings

        start = time.perf_counter()
        sparse = self.stage_bm25(query, depth, keep=keep)
        timings["bm25"] = ms(start)

        start = time.perf_counter()
        dense = self.stage_dense(
            emb, depth, approximate=system != "final_exact", keep=keep
        )
        timings["dense"] = ms(start)

        start = time.perf_counter()
        if system == "convex":
            ranking = convex_combine(dict(dense), dict(sparse), alpha)[:depth]
            timings["fusion"] = ms(start)
            return ranking, timings
        fused = rrf_fuse([sparse, dense], rrf_k)
        timings["fusion"] = ms(start)
        if system == "rrf":
            return fused, timings

        start = time.perf_counter()
        ranking = self.stage_rerank(query, fused, rerank_depth, use_cache=use_cache)
        timings["rerank"] = ms(start)
        if system == "final_interp":
            # RRF выдачи cross-encoder и выдачи первой стадии: реранкер не может один утопить документ
            start = time.perf_counter()
            head = rrf_fuse([ranking[:rerank_depth], fused[:rerank_depth]], rrf_k)
            ranking = head + list(fused[rerank_depth:])
            timings["fusion"] += ms(start)
        return ranking, timings

    def explain(self, query: str, doc_ids: list[str]) -> dict[str, dict[str, float]]:
        """Скоры каждой стадии для показа в демо"""
        bm25_scores = self.bm25.scores(query)
        emb = self.dense.encode_query(query)
        idx = {d: i for i, d in enumerate(self.doc_ids)}
        cosines = {d: float(self.dense.doc_embs[idx[d]] @ emb) for d in doc_ids}
        logits = self.reranker.score(
            query, doc_ids, [self.texts[d] for d in doc_ids], use_cache=False
        )
        return {
            d: {
                "bm25": bm25_scores.get(d, 0.0),
                "cosine": cosines[d],
                "ce_logit": logits[d],
            }
            for d in doc_ids
        }

    def ann_cells(self) -> np.ndarray:
        """Размеры ячеек IVF"""
        return np.array([len(c) for c in self.ann.invlists])
