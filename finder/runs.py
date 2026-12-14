"""Прогон всех систем по запросам, кэш выдач и сборка пула на разметку

Запуск: python -m finder.runs
"""

import json
import logging
import random
from pathlib import Path
from typing import TYPE_CHECKING

import numpy as np

from finder.config import (
    JUDGMENTS_DIR,
    POOL_DEPTH,
    POOL_PATH,
    POOL_ROUND2_PATH,
    POOL_ROUND3_PATH,
    QUERIES_PATH,
    RESULTS_DIR,
    SEED,
)
from finder.text import language_names, language_rank, ranked_language_names

if TYPE_CHECKING:
    from finder.engine import Engine

log = logging.getLogger(__name__)

RUNS_PATH = RESULTS_DIR / "runs.json"
# Выдачи первой, заранее зафиксированной версии текста документа (см. finder/text.py, doc_text)
RUNS_V1_PATH = RESULTS_DIR / "runs_v1.json"
JUDGE_WORDS = 120


def load_queries() -> list[dict]:
    """Запросы из judgments/queries.jsonl"""
    with open(QUERIES_PATH, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def variants() -> dict[str, dict]:
    """Все конфигурации: основные системы и варианты для абляций"""
    configs = {
        name: {"system": name}
        for name in (
            "bm25",
            "bm25_nostem",
            "dense",
            "dense_ann",
            "dense_bge",
            "rrf",
            "convex",
            "bm25_ce",
            "final",
            "final_exact",
            "final_interp",
        )
    }
    for depth in (10, 20, 100):
        configs[f"final@{depth}"] = {"system": "final", "rerank_depth": depth}
    for alpha in (0.3, 0.7):
        configs[f"convex@{alpha}"] = {"system": "convex", "alpha": alpha}
    for k in (10, 100):
        configs[f"rrf_k{k}"] = {"system": "rrf", "rrf_k": k}
    return configs


def run_all(
    engine: "Engine", queries: list[dict], depth: int = 100
) -> tuple[dict[str, dict[str, list[str]]], dict[str, dict[str, dict[str, float]]]]:
    """Выдачи (doc_id) и время стадий всех конфигураций на всех запросах"""
    runs, timings = {}, {}
    for system in ("bm25", "dense_bge", "final"):
        engine.search("warm up the models", system)
    for name, params in variants().items():
        params = dict(params)
        system = params.pop("system")
        # один прогревочный запрос вне замера, затем пустой кэш cross-encoder,
        # чтобы время каждой конфигурации было честным
        engine.search("warm up this configuration", system, **params)
        engine.reranker.cache.clear()
        runs[name], timings[name] = {}, {}
        for q in queries:
            ranking, timing = engine.search(q["text"], system, **params)
            runs[name][q["query_id"]] = [d for d, _ in ranking[:depth]]
            timings[name][q["query_id"]] = timing
        mean_ms = np.mean([sum(t.values()) for t in timings[name].values()])
        log.info("%-14s готово, среднее время %.1f мс", name, mean_ms)
    return runs, timings


def save_runs(
    runs: dict[str, dict[str, list[str]]],
    timings: dict[str, dict[str, dict[str, float]]],
    path: Path = RUNS_PATH,
) -> None:
    """Сохраняет выдачи и время"""
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump({"runs": runs, "timings": timings}, f)


def load_runs(
    path: Path = RUNS_PATH,
) -> tuple[dict[str, dict[str, list[str]]], dict[str, dict[str, dict[str, float]]]]:
    """Читает выдачи и время"""
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    return data["runs"], data["timings"]


def judge_languages(doc: dict, rank: dict[str, int] | None) -> list[str]:
    """Языки для судьи: названия, сначала частые в корпусе, и сколько всего"""
    names = ranked_language_names(doc["languages"], rank)
    total = len(language_names(doc["languages"]))
    return names + ([f"and {total - len(names)} more"] if total > len(names) else [])


def judge_view(doc: dict, rank: dict[str, int] | None = None) -> dict:
    """Что видит судья: id, название, теги и первые JUDGE_WORDS слов описания"""
    words = doc["description"].split()
    description = " ".join(words[:JUDGE_WORDS]) + (
        " ..." if len(words) > JUDGE_WORDS else ""
    )
    return {
        "doc_id": doc["doc_id"],
        "title": doc["title"],
        "tasks": doc["tasks"],
        "languages": judge_languages(doc, rank),
        "modalities": doc["modalities"],
        "license": doc["license"],
        "description": description,
    }


def build_pool(
    runs: dict[str, dict[str, list[str]]],
    queries: list[dict],
    by_id: dict[str, dict],
    rank: dict[str, int] | None = None,
    depth: int = POOL_DEPTH,
    skip: set[tuple[str, str]] | None = None,
) -> list[dict]:
    """Объединение топ-depth всех конфигураций, порядок внутри запроса перемешан с seed

    skip: пары, которые уже размечены и не нужны в этом пуле
    """
    rng = random.Random(SEED)
    pool = []
    for q in queries:
        qid = q["query_id"]
        doc_ids = sorted({d for run in runs.values() for d in run[qid][:depth]})
        doc_ids = [d for d in doc_ids if not skip or (qid, d) not in skip]
        rng.shuffle(doc_ids)
        pool.append({**q, "docs": [judge_view(by_id[d], rank) for d in doc_ids]})
    return [row for row in pool if row["docs"]]


# Раунд 1 показывал судье первые 10 кодов языка в порядке тегов HF (по алфавиту)
ROUND1_JUDGE_LANGUAGES = 10


def build_round2(
    runs: dict[str, dict[str, list[str]]],
    queries: list[dict],
    by_id: dict[str, dict],
    rank: dict[str, int],
) -> tuple[list[dict], int]:
    """Доразметка после исправления языков: новые пары топ-10 и пары с обрезанными языками

    Пары с обрезанными языками перемечаются: в раунде 1 судья мог не увидеть,
    что многоязычный датасет содержит нужный язык. Новые метки заменяют старые
    """
    with open(POOL_PATH, encoding="utf-8") as f:
        round1 = [json.loads(line) for line in f]
    judged = {(r["query_id"], d["doc_id"]) for r in round1 for d in r["docs"]}
    truncated = {
        (qid, doc_id)
        for qid, doc_id in judged
        if len(by_id[doc_id]["languages"]) > ROUND1_JUDGE_LANGUAGES
    }
    pool = build_pool(runs, queries, by_id, rank, skip=judged)
    by_query = {row["query_id"]: row for row in pool}
    rng = random.Random(SEED + 2)
    for q in queries:
        qid = q["query_id"]
        again = sorted(d for (q_id, d) in truncated if q_id == qid)
        if not again:
            continue
        row = by_query.setdefault(qid, {**q, "docs": []})
        row["docs"] += [judge_view(by_id[d], rank) for d in again]
        rng.shuffle(row["docs"])
    order = {q["query_id"]: i for i, q in enumerate(queries)}
    rows = sorted(by_query.values(), key=lambda r: order[r["query_id"]])
    return rows, len(truncated)


def write_batches(pool: list[dict], n_parts: int = 2, first_part: int = 1) -> None:
    """Пул в markdown-файлы для судей: запрос, нарратив и пронумерованные документы"""
    batch_dir = JUDGMENTS_DIR / "batches"
    batch_dir.mkdir(parents=True, exist_ok=True)
    size = (len(pool) + n_parts - 1) // n_parts
    for part in range(n_parts):
        lines = []
        for q in pool[part * size : (part + 1) * size]:
            lines.append(f"# {q['query_id']}: {q['text']}")
            lines.append(f"Narrative: {q['narrative']}")
            lines.append(f"Documents to judge: {len(q['docs'])}")
            lines.append("")
            for i, d in enumerate(q["docs"], 1):
                meta = "; ".join(
                    f"{k}: {', '.join(v) if isinstance(v, list) else v}"
                    for k, v in d.items()
                    if k in ("tasks", "languages", "modalities", "license") and v
                )
                lines.append(f"## {q['query_id']} | doc {i} | {d['doc_id']}")
                lines.append(f"Title: {d['title']}")
                if meta:
                    lines.append(meta)
                lines.append(d["description"])
                lines.append("")
        path = batch_dir / f"part{part + first_part}.md"
        path.write_text("\n".join(lines), encoding="utf-8")
        log.info(
            "%s: %d запросов", path.name, len(pool[part * size : (part + 1) * size])
        )


def write_pool(path: Path, rows: list[dict]) -> None:
    """Пул в jsonl"""
    with open(path, "w", encoding="utf-8") as f:
        f.writelines(json.dumps(row, ensure_ascii=False) + "\n" for row in rows)


def main(text_version: str = "v2") -> None:
    """Прогон всех конфигураций на версии текста v1 или v2 и сборка пула, если его еще нет

    Раунд 1 пула собран по выдачам v1, раунд 2 (доразметка) по выдачам v2.
    Оба пула заморожены в репозитории вместе с метками, повторный запуск их не трогает
    """
    from finder.engine import Engine

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    queries = load_queries()
    engine = Engine(text_version=text_version)
    runs, timings = run_all(engine, queries)
    save_runs(runs, timings, RUNS_V1_PATH if text_version == "v1" else RUNS_PATH)
    if text_version == "v1":
        if POOL_PATH.exists():
            log.info("пул раунда 1 заморожен: %s", POOL_PATH.name)
            return
        pool = build_pool(runs, queries, engine.by_id, engine.language_rank)
        write_pool(POOL_PATH, pool)
        sizes = [len(row["docs"]) for row in pool]
        log.info(
            "пул: %d пар, на запрос от %d до %d", sum(sizes), min(sizes), max(sizes)
        )
        write_batches(pool)
        return
    if POOL_ROUND2_PATH.exists() or not POOL_PATH.exists():
        log.info("пул раунда 2 заморожен или нет пула раунда 1, пул не трогаю")
        return
    rows, n_again = build_round2(runs, queries, engine.by_id, engine.language_rank)
    write_pool(POOL_ROUND2_PATH, rows)
    total = sum(len(r["docs"]) for r in rows)
    log.info("раунд 2: %d пар, из них перемечаем %d", total, n_again)
    write_batches(rows, n_parts=1, first_part=3)


def build_round3() -> None:
    """Доразметка пар топ-10, которых нет в пулах раундов 1 и 2

    Нужна после заморозки индекса IVF-PQ: старый индекс обучался на эмбеддингах,
    которые не сохранились, и новая выдача подняла в топ-10 несколько новых карточек.
    Судья видит карточку в версии v2, как во втором раунде
    """
    from finder.engine import load_corpus
    from finder.judges import load_pool

    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if POOL_ROUND3_PATH.exists():
        log.info("пул раунда 3 заморожен: %s", POOL_ROUND3_PATH.name)
        return
    queries = load_queries()
    docs = load_corpus()
    by_id = {d["doc_id"]: d for d in docs}
    judged = {(q, d) for q, ids in load_pool().items() for d in ids}
    runs = {}
    for version, path in (("v1", RUNS_V1_PATH), ("v2", RUNS_PATH)):
        with open(path, encoding="utf-8") as f:
            for system, run in json.load(f)["runs"].items():
                runs[f"{version}/{system}"] = run
    rows = build_pool(runs, queries, by_id, language_rank(docs), skip=judged)
    if not rows:
        log.info("все пары топ-10 уже размечены")
        return
    write_pool(POOL_ROUND3_PATH, rows)
    log.info("раунд 3: %d пар", sum(len(r["docs"]) for r in rows))
    write_batches(rows, n_parts=1, first_part=4)


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--text", choices=["v1", "v2"], default="v2")
    parser.add_argument(
        "--round3", action="store_true", help="собрать доразметку раунда 3"
    )
    args = parser.parse_args()
    if args.round3:
        build_round3()
    else:
        main(args.text)
