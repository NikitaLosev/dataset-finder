"""Интеграционные тесты: весь каскад на настоящем корпусе, моделях и разметке

Поднимают Engine на 15 000 карточек (эмбеддинги из cache/, иначе считаются заново)
и сверяют живую выдачу и пересчет метрик с тем, что лежит в results/.
Запуск: python -m pytest tests/test_integration.py, около 30 секунд с готовым кэшем
"""

import json
import unittest

from finder.config import RESULTS_DIR
from finder.engine import Engine
from finder.judges import JUDGES, load_labels, load_pool, qrels_with_rule
from finder.metrics import evaluate_run, mean_metrics, ndcg_at_k
from finder.runs import RUNS_V1_PATH, load_queries

DEFENSE_QUERIES = ("q03", "q07", "q13")
RUSSIAN_CODES = {"ru", "rus"}


def read_json(name: str) -> dict:
    return json.loads((RESULTS_DIR / name).read_text(encoding="utf-8"))


class TestCascade(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.engine = Engine(
            text_version="v2", with_alt=False, with_ablation_index=False
        )
        cls.queries = {q["query_id"]: q["text"] for q in load_queries()}
        cls.saved = read_json("runs.json")["runs"]
        cls.results = read_json("results.json")
        cls.qrels = qrels_with_rule("mean_up")

    def test_defense_queries_reproduce_saved_runs_and_ndcg(self) -> None:
        # живой Final на запросах защиты совпадает с сохраненным прогоном v2
        # и дает тот nDCG@10, который стоит в отчете и на слайде демо
        for qid in DEFENSE_QUERIES:
            ranking, _ = self.engine.search(self.queries[qid], "final", use_cache=False)
            top = [d for d, _ in ranking[:10]]
            self.assertEqual(top, self.saved["final"][qid][:10], qid)
            expected = self.results["per_query_v2"]["final"][qid]["nDCG@10"]
            self.assertAlmostEqual(ndcg_at_k(top, self.qrels[qid]), expected, places=9)

    def test_frozen_ivfpq_reproduces_saved_dense_ann(self) -> None:
        # замороженные центроиды и кодбуки дают ту же ANN-выдачу на другом запуске
        for qid in ("q01", "q09", "q25"):
            ranking, _ = self.engine.search(self.queries[qid], "dense_ann")
            self.assertEqual(
                [d for d, _ in ranking[:10]], self.saved["dense_ann"][qid][:10]
            )

    def test_reranker_only_reorders_head_of_fused_list(self) -> None:
        # cross-encoder переставляет топ-50 RRF и не трогает хвост,
        # а RRF состоит только из кандидатов двух первых стадий
        query = self.queries["q30"]
        fused, _ = self.engine.search(query, "rrf")
        final, _ = self.engine.search(query, "final", use_cache=False)
        bm25, _ = self.engine.search(query, "bm25")
        dense, _ = self.engine.search(query, "dense_ann")
        fused_ids = [d for d, _ in fused]
        final_ids = [d for d, _ in final]
        self.assertEqual(sorted(final_ids[:50]), sorted(fused_ids[:50]))
        self.assertEqual(final_ids[50:], fused_ids[50:])
        self.assertLessEqual(
            set(fused_ids), {d for d, _ in bm25} | {d for d, _ in dense}
        )
        self.assertNotEqual(final_ids[:10], fused_ids[:10])

    def test_language_prefilter_returns_only_that_language(self) -> None:
        # фильтр работает внутри первой стадии: выдача не пустая и вся на русском,
        # хотя без фильтра в топ-10 по этому запросу есть карточки без русского
        by_id = self.engine.by_id

        def is_russian(doc_id: str) -> bool:
            return bool(RUSSIAN_CODES & set(by_id[doc_id]["languages"]))

        query = self.queries["q02"]
        plain, _ = self.engine.search(query, "final", use_cache=False)
        self.assertFalse(all(is_russian(d) for d, _ in plain[:10]))
        filtered, _ = self.engine.search(
            query, "final", keep=is_russian, use_cache=False
        )
        self.assertGreaterEqual(len(filtered), 10)
        self.assertTrue(all(is_russian(d) for d, _ in filtered))


class TestEvaluationPipeline(unittest.TestCase):
    def test_labels_to_main_table(self) -> None:
        # метки четырех судей -> консенсус -> метрики по сохраненному прогону v1
        # повторяют главную таблицу отчета для всех пяти систем
        qrels = qrels_with_rule("mean_up")
        runs = json.loads(RUNS_V1_PATH.read_text(encoding="utf-8"))["runs"]
        for row in read_json("results.json")["main_table"]:
            means = mean_metrics(evaluate_run(runs[row["system"]], qrels))
            for metric in ("nDCG@10", "MAP", "MAP(2)", "MRR", "R@50"):
                self.assertAlmostEqual(
                    means[metric], row[metric], places=9, msg=row["system"]
                )
            self.assertEqual(means["judged@10"], 1.0)

    def test_every_pool_pair_has_four_valid_labels(self) -> None:
        # пул трех раундов полностью размечен каждым судьей метками 0, 1, 2
        pairs = {(q, d) for q, docs in load_pool().items() for d in docs}
        agreement = read_json("agreement.json")
        self.assertEqual(len(pairs), agreement["pairs"])
        for judge in JUDGES:
            labels = load_labels(judge)
            self.assertLessEqual(pairs, set(labels), judge)
            self.assertLessEqual({labels[p] for p in pairs}, {0, 1, 2})


if __name__ == "__main__":
    unittest.main()
