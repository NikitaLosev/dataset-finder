"""Модульные тесты ядра поиска, метрик, слияния, ANN и судей"""

import math
import unittest

import numpy as np

from finder.ann import (
    IvfPq,
    adc_scores,
    adc_table,
    exact_topk,
    flat_search,
    recall_at_k,
    split_subvectors,
)
from finder.bm25 import Bm25, Index
from finder.fusion import convex_combine, minmax_norm, rrf_fuse
from finder.judges import consensus
from finder.metrics import (
    average_precision,
    condense,
    fleiss_kappa,
    holm,
    ndcg_at_k,
    randomization_test,
    reciprocal_rank,
    weighted_kappa,
)


class TestBm25AndFusion(unittest.TestCase):
    def test_bm25_exact_formula_tie_break_and_keep(self) -> None:
        texts = {
            "b": "alpha beta",
            "a": "alpha beta",
            "c": "gamma delta epsilon",
        }
        index = Index(texts, tokenizer=str.split)
        bm25 = Bm25(index, k1=1.2, b=0.75)

        # avgdl = (2 + 2 + 3) / 3 = 7/3; df("alpha") = 2, N = 3
        expected_idf = math.log(1 + (3 - 2 + 0.5) / (2 + 0.5))
        norm_ab = 1.2 * (1 - 0.75 + 0.75 * 2 / (7 / 3))
        expected_score = expected_idf * 1 * (1.2 + 1) / (1 + norm_ab)

        res = bm25.search("alpha", depth=10)
        self.assertEqual([d for d, _ in res], ["a", "b"])
        self.assertAlmostEqual(res[0][1], expected_score, places=10)
        self.assertAlmostEqual(res[1][1], expected_score, places=10)

        self.assertEqual(bm25.search("unknown", depth=10), [])
        kept = bm25.search("alpha", depth=10, keep=lambda doc_id: doc_id == "b")
        self.assertEqual([d for d, _ in kept], ["b"])

    def test_fusion_rrf_and_convex(self) -> None:
        r1 = [("d1", 10.0), ("d2", 5.0)]
        r2 = [("d2", 0.9), ("d3", 0.1)]
        fused = dict(rrf_fuse([r1, r2], k=60))
        self.assertAlmostEqual(fused["d2"], 1 / 62 + 1 / 61, places=12)
        self.assertAlmostEqual(fused["d1"], 1 / 61, places=12)
        self.assertAlmostEqual(fused["d3"], 1 / 62, places=12)

        self.assertEqual(minmax_norm({"x": 3.0, "y": 3.0}), {"x": 1.0, "y": 1.0})
        # единственная находка BM25 должна обгонять документ, которого BM25 не нашел
        lone = dict(convex_combine({"a": 0.9, "b": 0.1}, {"b": 7.0}, 0.5))
        self.assertGreater(lone["b"], 0.5 * 0.0 + 0.5 * 0.0)
        self.assertAlmostEqual(lone["b"], 0.5, places=12)

        combined = dict(
            convex_combine({"d1": 1.0, "d2": 0.0}, {"d2": 1.0, "d3": 0.0}, 0.5)
        )
        self.assertAlmostEqual(combined["d1"], 0.5, places=12)
        self.assertAlmostEqual(combined["d2"], 0.5, places=12)
        self.assertAlmostEqual(combined["d3"], 0.0, places=12)


class TestMetricsAndJudges(unittest.TestCase):
    def test_ndcg_and_condensed_invariance(self) -> None:
        qrel = {"d1": 2, "d2": 1, "d3": 0}
        ranking = ["d1", "d3", "d2"]
        # gains [3, 0, 1], ideal [3, 1, 0]
        expected = (3.0 / math.log2(2) + 1.0 / math.log2(4)) / (
            3.0 / math.log2(2) + 1.0 / math.log2(3)
        )
        self.assertAlmostEqual(ndcg_at_k(ranking, qrel, k=10), expected, places=12)

        padded = ["unjudged_1", "d3", "unjudged_2", "d2", "d1"]
        base = ["d3", "d2", "d1"]
        self.assertEqual(condense(padded, qrel), base)
        self.assertAlmostEqual(
            average_precision(condense(padded, qrel), qrel),
            average_precision(base, qrel),
            places=12,
        )
        self.assertAlmostEqual(
            reciprocal_rank(condense(padded, qrel), qrel),
            reciprocal_rank(base, qrel),
            places=12,
        )

    def test_holm_and_randomization(self) -> None:
        adjusted = holm([0.01, 0.04, 0.03])
        self.assertAlmostEqual(adjusted[0], 0.03, places=12)
        self.assertAlmostEqual(adjusted[1], 0.06, places=12)
        self.assertAlmostEqual(adjusted[2], 0.06, places=12)

        self.assertEqual(randomization_test(np.zeros(10), n_resamples=200, seed=1), 1.0)
        p1 = randomization_test(np.array([1.0, 2.0, 3.0, 4.0]), n_resamples=500, seed=7)
        p2 = randomization_test(np.array([1.0, 2.0, 3.0, 4.0]), n_resamples=500, seed=7)
        self.assertEqual(p1, p2)
        # точный p для четырех положительных разниц: 2 из 16 перестановок знаков
        p_exact = randomization_test(
            np.array([1.0, 2.0, 3.0, 4.0]), n_resamples=20_000, seed=3
        )
        self.assertAlmostEqual(p_exact, 2 / 16, delta=0.01)

    def test_average_precision_values(self) -> None:
        qrel = {"d1": 2, "d2": 1, "d3": 0}
        self.assertAlmostEqual(
            average_precision(["d1", "d3", "d2"], qrel), (1 + 2 / 3) / 2, places=12
        )
        self.assertAlmostEqual(
            average_precision(["d1", "d3", "d2"], qrel, threshold=2), 1.0, places=12
        )
        self.assertAlmostEqual(
            reciprocal_rank(["d3", "d2", "d1"], qrel), 1 / 2, places=12
        )

    def test_kappas_and_consensus(self) -> None:
        labels = np.array([[0, 0, 0], [1, 1, 1], [2, 2, 2]])
        self.assertAlmostEqual(
            weighted_kappa(labels[:, 0], labels[:, 1]), 1.0, places=12
        )
        self.assertAlmostEqual(fleiss_kappa(labels), 1.0, places=12)
        # с несогласием: квадратичная каппа и Флейс посчитаны вручную
        self.assertAlmostEqual(
            weighted_kappa([0, 1, 2, 0], [1, 2, 0, 0]), -1 / 11, places=12
        )
        mixed = np.array([[0, 0, 1], [1, 1, 1], [2, 2, 0], [0, 1, 2]])
        self.assertAlmostEqual(fleiss_kappa(mixed), 5 / 47, places=12)

        self.assertEqual(consensus([1, 1, 2, 2], "mean_up"), 2)
        self.assertEqual(consensus([1, 1, 2, 2], "mean_down"), 1)
        self.assertEqual(consensus([0, 0, 1, 1], "mean_up"), 1)
        self.assertEqual(consensus([0, 0, 1, 1], "mean_down"), 0)


class TestAnn(unittest.TestCase):
    def test_flat_search_and_ivfpq_exact_recovery(self) -> None:
        rng = np.random.default_rng(42)
        raw = rng.normal(size=(40, 16)).astype(np.float32)
        X = raw / np.linalg.norm(raw, axis=1, keepdims=True)
        norms = (X**2).sum(axis=1)
        q = X[0]

        exact = exact_topk(q, X, 10)
        self.assertTrue(np.array_equal(flat_search(q, X, norms, 10), exact))
        # k >= N не должен падать на argpartition
        self.assertEqual(len(flat_search(q, X, norms, 50)), 40)

        ann = IvfPq(X, nlist=4, m=4, k=8, seed=42, n_iter=5)
        ivf_ids, scanned = ann.search_ivf(q, nprobe=4, k=10)
        self.assertEqual(scanned, 40)
        self.assertTrue(np.array_equal(ivf_ids, exact))

        ivfpq_ids, _ = ann.search(q, nprobe=4, shortlist=40, k=10)
        self.assertEqual(recall_at_k(ivfpq_ids, exact), 1.0)

        # ADC равна квадрату расстояния до восстановленного по кодам вектора
        rec = np.concatenate(
            [ann.codebooks[j][ann.codes[:, j]] for j in range(ann.codebooks.shape[0])],
            axis=1,
        )
        expected = ((rec - q) ** 2).sum(axis=1)
        np.testing.assert_allclose(
            adc_scores(ann.codes, adc_table(q, ann.codebooks)),
            expected,
            rtol=1e-4,
            atol=1e-5,
        )

        single_cell = IvfPq(X, nlist=1, m=4, k=8, seed=42, n_iter=5)
        self.assertEqual(single_cell.centroids.shape, (1, 16))
        self.assertEqual(single_cell.ivf_inertia, [])

    def test_frozen_index_reproduces_codes(self) -> None:
        rng = np.random.default_rng(7)
        raw = rng.normal(size=(60, 16)).astype(np.float32)
        X = raw / np.linalg.norm(raw, axis=1, keepdims=True)
        trained = IvfPq(X, nlist=4, m=4, k=8, seed=1, n_iter=5)
        frozen = IvfPq(
            X,
            nlist=4,
            m=4,
            k=8,
            seed=999,
            trained=(trained.centroids, trained.codebooks),
        )
        np.testing.assert_array_equal(frozen.codes, trained.codes)
        np.testing.assert_array_equal(frozen.assignment, trained.assignment)
        with self.assertRaises(ValueError):
            IvfPq(
                X,
                nlist=5,
                m=4,
                k=8,
                seed=1,
                trained=(trained.centroids, trained.codebooks),
            )

    def test_split_subvectors_invalid_m(self) -> None:
        with self.assertRaises(ValueError):
            split_subvectors(np.zeros((4, 16), dtype=np.float32), m=5)


if __name__ == "__main__":
    unittest.main()
