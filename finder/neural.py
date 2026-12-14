"""Предобученные энкодеры: bi-encoder дает векторы, cross-encoder дает логиты; поиск и реранк наши"""

import hashlib
import logging

import numpy as np
import torch
from sentence_transformers import CrossEncoder, SentenceTransformer

from finder.config import CACHE_DIR, ENCODE_BATCH, MODEL_REVISIONS

log = logging.getLogger(__name__)

QUERY_PREFIX = {
    "BAAI/bge-small-en-v1.5": "Represent this sentence for searching relevant passages: ",
}


def device() -> str:
    """mps на маке, cuda на Kaggle и Colab, иначе cpu"""
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def l2_normalize(vectors: np.ndarray) -> np.ndarray:
    """Делит каждую строку на ее L2-норму"""
    return vectors / np.linalg.norm(vectors, axis=-1, keepdims=True)


class BiEncoder:
    """Bi-encoder: эмбеддинги документов с кэшем на диске и точный косинусный поиск"""

    def __init__(self, name: str, doc_ids: list[str], texts: list[str]) -> None:
        self.name = name
        self.model = SentenceTransformer(
            name, device=device(), revision=MODEL_REVISIONS[name]
        )
        self.doc_ids = doc_ids
        digest = hashlib.sha1(("\n".join(texts) + name).encode()).hexdigest()[:12]
        path = CACHE_DIR / f"emb_{name.replace('/', '_')}_{digest}.npy"
        if path.exists():
            self.doc_embs = np.load(path)
        else:
            log.info("считаю эмбеддинги %s для %d документов", name, len(texts))
            CACHE_DIR.mkdir(parents=True, exist_ok=True)
            self.doc_embs = self.encode(texts).astype(np.float32)
            np.save(path, self.doc_embs)

    def encode(self, texts: list[str]) -> np.ndarray:
        """L2-нормированные эмбеддинги"""
        vectors = self.model.encode(
            texts,
            batch_size=ENCODE_BATCH,
            normalize_embeddings=False,
            show_progress_bar=False,
            convert_to_numpy=True,
        )
        return l2_normalize(vectors)

    def encode_query(self, query: str) -> np.ndarray:
        """Эмбеддинг запроса с префиксом модели, если он нужен"""
        return self.encode([QUERY_PREFIX.get(self.name, "") + query])[0].astype(
            np.float32
        )

    def scores(self, query_emb: np.ndarray) -> np.ndarray:
        """Косинус запроса со всеми документами"""
        return self.doc_embs @ query_emb

    def search(
        self, query_emb: np.ndarray, depth: int, allowed: np.ndarray | None = None
    ) -> list[tuple[str, float]]:
        """Точный top-depth по косинусу, при равенстве по порядку в корпусе

        allowed: индексы документов, среди которых ищем (фильтр по тегам в демо)
        """
        cosines = self.scores(query_emb)
        ids = np.arange(len(cosines)) if allowed is None else allowed
        order = ids[np.lexsort((ids, -cosines[ids]))[:depth]]
        return [(self.doc_ids[i], float(cosines[i])) for i in order]


class Reranker:
    """Cross-encoder: логит релевантности пары запрос-документ, порядок по убыванию логита"""

    def __init__(self, name: str) -> None:
        self.name = name
        self.model = CrossEncoder(name, device=device(), revision=MODEL_REVISIONS[name])
        self.cache = {}

    def score(
        self,
        query: str,
        doc_ids: list[str],
        texts: list[str],
        use_cache: bool = True,
    ) -> dict[str, float]:
        """Логиты для пар (query, doc), при use_cache=True с кэшем по паре"""
        if not doc_ids:
            return {}
        if not use_cache:
            logits = self.model.predict(
                [(query, t) for t in texts],
                batch_size=ENCODE_BATCH,
                show_progress_bar=False,
            )
            return {d: float(logit) for d, logit in zip(doc_ids, logits, strict=True)}
        missing = [
            (d, t)
            for d, t in zip(doc_ids, texts, strict=True)
            if (query, d) not in self.cache
        ]
        if missing:
            logits = self.model.predict(
                [(query, t) for _, t in missing],
                batch_size=ENCODE_BATCH,
                show_progress_bar=False,
            )
            for (doc_id, _), logit in zip(missing, logits, strict=True):
                self.cache[(query, doc_id)] = float(logit)
        return {d: self.cache[(query, d)] for d in doc_ids}
