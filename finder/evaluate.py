"""Оценка всех систем по разметке: главная таблица, абляции, значимость, судьи, разбор ошибок

Подтверждающая часть: версия v1 (текст документа и системы зафиксированы до разметки),
поправка Холма только по заранее заявленным сравнениям.
Разведочная часть: все, что придумано после меток (final_interp, исправление языков v2, convex),
отдельное семейство тестов.
Запуск: python -m finder.evaluate (нужны results/runs_v1.json, results/runs.json и метки судей)
"""

import json
import logging

import numpy as np

from finder.config import JUDGES, RESULTS_DIR, SEED
from finder.engine import SYSTEMS, load_corpus
from finder.judges import CONSENSUS_RULES, build_qrels, qrels_with_rule
from finder.metrics import (
    evaluate_run,
    holm,
    kendall_tau,
    mean_metrics,
    ndcg_at_k,
    paired_test,
)
from finder.runs import RUNS_PATH, RUNS_V1_PATH, load_queries, load_runs

log = logging.getLogger(__name__)

MAIN_ROWS = [
    ("baseline", "bm25"),
    ("neural", "dense"),
    ("neural", "bm25_ce"),
    ("hybrid", "rrf"),
    ("final", "final"),
]
ABLATIONS = {
    "Реранкер: убрать, поставить на BM25, смешать с первой стадией": [
        "rrf",
        "bm25_ce",
        "final",
        "final_interp",
    ],
    "Фьюжн: RRF против convex": [
        "rrf_k10",
        "rrf",
        "rrf_k100",
        "convex@0.3",
        "convex",
        "convex@0.7",
    ],
    "Глубина реранка k": ["final@10", "final@20", "final", "final@100"],
    "Энкодер": ["dense", "dense_bge"],
    "ANN вместо точного поиска": ["dense", "dense_ann", "final_exact", "final"],
    "Токенизация BM25": ["bm25_nostem", "bm25"],
}
# Заявлены до разметки, на v1
CONFIRMATORY = [
    ("final", "bm25"),
    ("dense", "bm25"),
    ("rrf", "bm25"),
    ("final", "rrf"),
    ("final", "bm25_ce"),
]
# Придуманы после предварительных меток или разбора ошибок: (версия, система, версия, база)
EXPLORATORY = [
    ("v1", "final_interp", "v1", "final"),
    ("v1", "final_interp", "v1", "bm25"),
    ("v1", "convex", "v1", "rrf"),
    ("v2", "final", "v1", "final"),
    ("v2", "final_interp", "v1", "final"),
]
TEST_METRICS = ["nDCG@10", "MAP"]
FIX_SYSTEMS = ["bm25", "dense", "rrf", "final", "final_interp"]
LANGUAGE_QUERIES = ["q02", "q08", "q18", "q25"]
NAMES = {
    **SYSTEMS,
    "final@10": "Final, реранк топ-10",
    "final@20": "Final, реранк топ-20",
    "final@100": "Final, реранк топ-100",
    "convex@0.3": "Hybrid convex 0.3",
    "convex@0.7": "Hybrid convex 0.7",
    "rrf_k10": "Hybrid RRF k=10",
    "rrf_k100": "Hybrid RRF k=100",
}
METRICS = ["nDCG@10", "MAP", "MAP(2)", "MRR", "R@50", "judged@10"]
FLOOR_PERMUTATIONS = 200


def latency(timings: dict[str, dict[str, float]]) -> dict[str, float]:
    """Медиана полного времени и медианы по стадиям по 30 запросам, мс

    Медиана, а не среднее: на MPS отдельные вызовы энкодера изредка занимают
    около 0,5 с, и три таких выброса из 30 поднимали среднее dense с 13 до 99 мс
    """
    stages = sorted({s for t in timings.values() for s in t})
    return {
        "total_ms": float(np.median([sum(t.values()) for t in timings.values()])),
        **{
            f"{s}_ms": float(np.median([t.get(s, 0.0) for t in timings.values()]))
            for s in stages
        },
    }


def row(
    name: str, means: dict[str, dict[str, float]], lat: dict[str, dict[str, float]]
) -> dict:
    """Строка таблицы"""
    return {
        "system": name,
        "name": NAMES.get(name, name),
        **means[name],
        "latency_ms": lat[name]["total_ms"],
    }


def check_judged(means: dict[str, dict[str, dict[str, float]]]) -> None:
    """Каждый документ топ-10 каждой конфигурации должен быть размечен"""
    holes = {
        f"{version}/{name}": m["judged@10"]
        for version, systems in means.items()
        for name, m in systems.items()
        if m["judged@10"] < 1
    }
    if holes:
        raise ValueError(
            f"в топ-10 есть неразмеченные документы: {holes}. Нужна доразметка пула"
        )


def run_tests(
    pairs: list[tuple[str, str, str, str]],
    per_query: dict[str, dict[str, dict[str, dict[str, float]]]],
    qrels: dict[str, dict[str, int]],
) -> list[dict]:
    """Парные тесты для семейства сравнений, Холм по всему семейству (все метрики)"""
    tests = []
    for metric in TEST_METRICS:
        for v_sys, system, v_base, baseline in pairs:
            a = [per_query[v_sys][system][q][metric] for q in qrels]
            b = [per_query[v_base][baseline][q][metric] for q in qrels]
            same_version = v_sys == v_base == "v1"
            name = (
                f"{system} vs {baseline}"
                if same_version
                else f"{system} {v_sys} vs {baseline} {v_base}"
            )
            tests.append({"metric": metric, "comparison": name, **paired_test(a, b)})
    for t, p in zip(tests, holm([t["randomization p"] for t in tests]), strict=True):
        t["Holm p"] = p
    return tests


def judge_stability(
    runs: dict[str, dict[str, list[str]]],
    per_judge: dict[str, dict[str, dict[str, int]]],
    systems: list[str],
) -> dict[str, dict]:
    """Порядок систем по nDCG@10 под метками каждого судьи"""
    result = {}
    for judge, qrels in per_judge.items():
        scores = {
            s: mean_metrics(evaluate_run(runs[s], qrels))["nDCG@10"] for s in systems
        }
        result[judge] = {
            "nDCG@10": scores,
            "order": sorted(systems, key=lambda s: -scores[s]),
        }
    return result


def stability_report(
    runs: dict[str, dict[str, list[str]]],
    per_judge: dict[str, dict[str, dict[str, int]]],
    means: dict[str, dict[str, float]],
) -> dict[str, dict]:
    """Тау Кендалла порядка систем каждого судьи с консенсусом: 5 главных и все 18 конфигураций"""
    main_systems = [name for _, name in MAIN_ROWS]
    report = {}
    for label, systems in (("main", main_systems), ("all", list(runs))):
        stability = judge_stability(runs, per_judge, systems)
        consensus_order = sorted(systems, key=lambda s: -means[s]["nDCG@10"])
        for judge in stability:
            stability[judge]["kendall_tau_vs_consensus"] = kendall_tau(
                stability[judge]["order"], consensus_order
            )
        report[label] = {"consensus_order": consensus_order, "judges": stability}
    return report


def sensitivity(runs: dict[str, dict[str, list[str]]]) -> list[dict]:
    """Главные системы при разных правилах сведения меток"""
    rows = []
    for rule in CONSENSUS_RULES:
        qrels = qrels_with_rule(rule)
        for _, name in [*MAIN_ROWS, ("post hoc", "final_interp")]:
            m = mean_metrics(evaluate_run(runs[name], qrels))
            rows.append(
                {
                    "rule": rule,
                    "name": NAMES[name],
                    "nDCG@10": m["nDCG@10"],
                    "MAP": m["MAP"],
                }
            )
    return rows


def pool_floor(qrels: dict[str, dict[str, int]]) -> dict[str, float]:
    """Пол: nDCG@10 случайного порядка всех размеченных документов запроса.
    Пул собран из топ-10 хороших систем, поэтому и случайный порядок пула получает высокий nDCG"""
    rng = np.random.default_rng(SEED)
    per_query = []
    for qrel in qrels.values():
        docs = sorted(qrel)
        scores = [
            ndcg_at_k([docs[i] for i in rng.permutation(len(docs))], qrel)
            for _ in range(FLOOR_PERMUTATIONS)
        ]
        per_query.append(float(np.mean(scores)))
    relevant = [
        sum(r >= 1 for r in qrel.values()) / len(qrel) for qrel in qrels.values()
    ]
    return {
        "random_pool_ndcg@10": float(np.mean(per_query)),
        "share_relevant_in_pool": float(np.mean(relevant)),
        "queries_with_10plus_relevant": int(
            sum(sum(r >= 1 for r in qrel.values()) >= 10 for qrel in qrels.values())
        ),
    }


def error_analysis(
    queries: list[dict],
    runs: dict[str, dict[str, dict[str, list[str]]]],
    per_query: dict[str, dict[str, dict[str, dict[str, float]]]],
    qrels: dict[str, dict[str, int]],
    per_judge: dict[str, dict[str, dict[str, int]]],
    by_id: dict[str, dict],
    n: int = 5,
) -> list[dict]:
    """5 запросов с худшим nDCG@10 заранее зафиксированной финальной системы (v1)"""
    text = {q["query_id"]: q for q in queries}
    pq = per_query["v1"]
    worst = sorted(qrels, key=lambda q: (pq["final"][q]["nDCG@10"], q))[:n]
    final = runs["v1"]["final"]

    def rank(system, qid, d, version="v1"):
        ranking = runs[version][system][qid]
        return ranking.index(d) + 1 if d in ranking else None

    cases = []
    for qid in worst:
        relevant = sorted(d for d, r in qrels[qid].items() if r == 2)
        missed = [d for d in relevant if d not in final[qid][:10]]
        cases.append(
            {
                "query_id": qid,
                "query": text[qid]["text"],
                "type": text[qid]["type"],
                "final_ndcg": pq["final"][qid]["nDCG@10"],
                "bm25_ndcg": pq["bm25"][qid]["nDCG@10"],
                "dense_ndcg": pq["dense"][qid]["nDCG@10"],
                "rrf_ndcg": pq["rrf"][qid]["nDCG@10"],
                "final_interp_ndcg": pq["final_interp"][qid]["nDCG@10"],
                "v2_final_ndcg": per_query["v2"]["final"][qid]["nDCG@10"],
                "v2_final_interp_ndcg": per_query["v2"]["final_interp"][qid]["nDCG@10"],
                "n_relevant": sum(r >= 1 for r in qrels[qid].values()),
                "n_highly_relevant": len(relevant),
                "top5": [
                    {
                        "doc_id": d,
                        "label": qrels[qid].get(d),
                        "judges": {j: per_judge[j][qid].get(d) for j in JUDGES},
                        "snippet": by_id[d]["description"][:200],
                    }
                    for d in final[qid][:5]
                ],
                "missed": [
                    {
                        "doc_id": d,
                        "final_rank": rank("final", qid, d),
                        "rrf_rank": rank("rrf", qid, d),
                        "bm25_rank": rank("bm25", qid, d),
                        "dense_rank": rank("dense", qid, d),
                        "v2_final_rank": rank("final", qid, d, "v2"),
                        "snippet": by_id[d]["description"][:200],
                    }
                    for d in missed[:3]
                ],
            }
        )
    return cases


def language_fix(
    per_query: dict[str, dict[str, dict[str, dict[str, float]]]],
) -> dict[str, list[dict]]:
    """До (v1) и после (v2) исправления языков в тексте документа, на одних итоговых метках"""
    table = []
    for s in FIX_SYSTEMS:
        b = mean_metrics(per_query["v1"][s])
        a = mean_metrics(per_query["v2"][s])
        table.append(
            {
                "name": NAMES[s],
                "nDCG@10 v1": b["nDCG@10"],
                "nDCG@10 v2": a["nDCG@10"],
                "MAP v1": b["MAP"],
                "MAP v2": a["MAP"],
                "MAP(2) v1": b["MAP(2)"],
                "MAP(2) v2": a["MAP(2)"],
            }
        )
    queries = [
        {
            "query": qid,
            **{
                f"{s} v1 / v2": f"{per_query['v1'][s][qid]['nDCG@10']:.3f} / "
                f"{per_query['v2'][s][qid]['nDCG@10']:.3f}"
                for s in FIX_SYSTEMS
            },
        }
        for qid in LANGUAGE_QUERIES
    ]
    return {"table": table, "language_queries": queries}


def markdown_table(rows: list[dict], columns: list[str]) -> str:
    """Таблица markdown из списка словарей"""
    head = "| " + " | ".join(columns) + " |\n|" + "---|" * len(columns) + "\n"
    body = ""
    for r in rows:
        cells = [
            f"{r[c]:.3f}" if isinstance(r[c], float) else str(r[c]) for c in columns
        ]
        body += "| " + " | ".join(cells) + " |\n"
    return head + body


TEST_COLUMNS = [
    "metric",
    "comparison",
    "mean diff",
    "CI low",
    "CI high",
    "t-test p",
    "Wilcoxon p",
    "randomization p",
    "Holm p",
    "wins",
    "losses",
    "ties",
]


def write_report(results: dict) -> str:
    """results/report.md"""
    columns = ["stage", "name", *METRICS, "latency_ms"]
    report = "## Главная таблица (v1, заранее зафиксированная версия)\n\n"
    report += markdown_table(results["main_table"], columns)
    for title, rows in results["ablations"].items():
        report += f"\n## Абляция (v1): {title}\n\n" + markdown_table(rows, columns[1:])
    report += "\n## Подтверждающие тесты (Холм по всему семейству)\n\n"
    report += markdown_table(results["significance"], TEST_COLUMNS)
    report += "\n## Разведочные тесты (придуманы после меток, свое семейство Холма)\n\n"
    report += markdown_table(results["exploratory"]["tests"], TEST_COLUMNS)
    fix = results["exploratory"]["language_fix"]
    report += "\n## Исправление языков в тексте документа: v1 и v2\n\n"
    report += markdown_table(fix["table"], list(fix["table"][0]))
    report += "\n" + markdown_table(
        fix["language_queries"], list(fix["language_queries"][0])
    )
    report += "\n## Чувствительность к правилу сведения меток (v1)\n\n"
    report += markdown_table(results["sensitivity"], ["rule", "name", "nDCG@10", "MAP"])
    report += "\n## Пол: случайный порядок размеченных документов\n\n"
    report += json.dumps(results["pool_floor"], ensure_ascii=False) + "\n"
    round2 = results["agreement"].get("round2")
    if round2:
        r2 = {k: v for k, v in round2.items() if k != "changes"}
        report += "\n## Второй раунд разметки\n\n" + json.dumps(r2, ensure_ascii=False)
        report += "\n"
    (RESULTS_DIR / "report.md").write_text(report, encoding="utf-8")
    return report


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    queries = load_queries()
    runs_v1, timings_v1 = load_runs(RUNS_V1_PATH)
    runs_v2, timings_v2 = load_runs(RUNS_PATH)
    runs = {"v1": runs_v1, "v2": runs_v2}
    qrels, per_judge, agreement = build_qrels()
    by_id = {d["doc_id"]: d for d in load_corpus()}

    per_query = {
        v: {name: evaluate_run(run, qrels) for name, run in r.items()}
        for v, r in runs.items()
    }
    means = {
        v: {name: mean_metrics(pq) for name, pq in per_query[v].items()}
        for v in per_query
    }
    check_judged(means)
    lat = {name: latency(t) for name, t in timings_v1.items()}
    lat_v2 = {name: latency(t) for name, t in timings_v2.items()}

    results = {
        "n_queries": len(qrels),
        "main_table": [
            {"stage": stage, **row(name, means["v1"], lat)} for stage, name in MAIN_ROWS
        ],
        "ablations": {
            title: [row(n, means["v1"], lat) for n in names]
            for title, names in ABLATIONS.items()
        },
        "significance": run_tests(
            [("v1", s, "v1", b) for s, b in CONFIRMATORY], per_query, qrels
        ),
        "exploratory": {
            "tests": run_tests(EXPLORATORY, per_query, qrels),
            "language_fix": language_fix(per_query),
            "v2_table": [row(n, means["v2"], lat_v2) for n in FIX_SYSTEMS],
        },
        "sensitivity": sensitivity(runs_v1),
        "pool_floor": pool_floor(qrels),
        "judge_stability": stability_report(runs_v1, per_judge, means["v1"]),
        "agreement": agreement,
        "per_query": per_query["v1"],
        "per_query_v2": per_query["v2"],
        "latency": lat,
        "latency_v2": lat_v2,
        "error_analysis": error_analysis(
            queries, runs, per_query, qrels, per_judge, by_id
        ),
    }
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    log.info(write_report(results))


if __name__ == "__main__":
    main()
