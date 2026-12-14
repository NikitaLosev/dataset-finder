"""Инвертированный индекс и BM25 руками (из ДЗ 1 и ДЗ 2)"""

import math
from collections import Counter, defaultdict
from collections.abc import Callable

from finder.config import BM25_B, BM25_K1
from finder.text import tokenize


def top(scores: dict[str, float], depth: int) -> list[tuple[str, float]]:
    """Первые depth документов по убыванию скора, при равном скоре по doc_id"""
    return sorted(scores.items(), key=lambda item: (-item[1], item[0]))[:depth]


class Index:
    """Инвертированный индекс term -> [(doc_id, tf)] и длины документов"""

    def __init__(
        self, texts: dict[str, str], tokenizer: Callable[[str], list[str]] = tokenize
    ) -> None:
        self.tokenizer = tokenizer
        self.postings = defaultdict(list)
        self.doc_lengths = {}
        for doc_id, text in texts.items():
            tokens = tokenizer(text)
            self.doc_lengths[doc_id] = len(tokens)
            for term, tf in Counter(tokens).items():
                self.postings[term].append((doc_id, tf))
        self.n_docs = len(self.doc_lengths)
        self.avgdl = sum(self.doc_lengths.values()) / self.n_docs

    def memory_bytes(self) -> int:
        """Оценка памяти постингов: 8 байт на (doc_id, tf)"""
        return 8 * sum(len(p) for p in self.postings.values())


class Bm25:
    """BM25: idf = ln(1 + (N - df + 0.5) / (df + 0.5)), tf-часть tf (k1 + 1) / (tf + k1 (1 - b + b dl / avgdl))"""

    def __init__(self, index: Index, k1: float = BM25_K1, b: float = BM25_B) -> None:
        self.index = index
        self.k1 = k1
        self.b = b
        self.idf = {}
        for term, postings in index.postings.items():
            df = len(postings)
            self.idf[term] = math.log(1 + (index.n_docs - df + 0.5) / (df + 0.5))
        self.norms = {
            doc_id: k1 * (1 - b + b * length / index.avgdl)
            for doc_id, length in index.doc_lengths.items()
        }

    def scores(self, query: str) -> dict[str, float]:
        """Скор BM25 каждого документа, где есть хотя бы один терм запроса"""
        scores = defaultdict(float)
        for term in dict.fromkeys(self.index.tokenizer(query)):
            idf = self.idf.get(term)
            if idf is None:
                continue
            for doc_id, tf in self.index.postings[term]:
                scores[doc_id] += idf * tf * (self.k1 + 1) / (tf + self.norms[doc_id])
        return scores

    def search(
        self,
        query: str,
        depth: int,
        keep: Callable[[str], bool] | None = None,
    ) -> list[tuple[str, float]]:
        """Топ-depth по BM25; keep отбрасывает документы до отбора топа"""
        scores = self.scores(query)
        if keep is not None:
            scores = {d: v for d, v in scores.items() if keep(d)}
        return top(scores, depth)
