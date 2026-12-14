"""Загрузка карточек датасетов Hugging Face и сборка корпуса

Запуск: python -m finder.ingest
Сырые ответы API сохраняются в data/raw_api.jsonl.gz, корпус в data/corpus.jsonl.gz.
Корпус заморожен в репозитории: API меняется каждый день, а числа должны воспроизводиться
"""

import gzip
import json
import logging
import re
import time
from pathlib import Path

import requests

from finder.config import (
    API_PAGES,
    API_URL,
    CORPUS_PATH,
    DATA_DIR,
    MAX_DOCS,
    MIN_WORDS,
    RAW_PATH,
)

BOILERPLATE = [
    "more information needed",
    "this dataset card aims to be a base template",
    "dataset card for dataset name",
    "this dataset was created with distilabel",
    "this dataset was generated with distilabel",
    "this dataset has been automatically created",
    "dataset automatically created during the evaluation run",
]
log = logging.getLogger(__name__)
SEE_MORE = re.compile(r"…?\s*See the full description on the dataset page:.*$", re.S)


def fetch_pages(pages: int) -> list[dict]:
    """Скачивает страницы API по курсору, сортировка по скачиваниям"""
    url = f"{API_URL}?limit=1000&full=true&sort=downloads&direction=-1"
    rows = []
    for page in range(pages):
        for attempt in range(5):
            response = requests.get(url, timeout=60)
            if response.status_code == 200:
                break
            time.sleep(5 * (attempt + 1))
        response.raise_for_status()
        rows.extend(response.json())
        log.info("страница %d: всего %d", page + 1, len(rows))
        next_link = response.links.get("next")
        if not next_link:
            break
        url = next_link["url"]
    return rows


def clean_description(text: str | None) -> str:
    """Убирает хвост 'See the full description' и лишние пробелы"""
    text = SEE_MORE.sub("", text or "")
    return re.sub(r"\s+", " ", text).strip()


def tag_values(tags: list[str], prefix: str) -> list[str]:
    """Значения тегов вида prefix:value"""
    return [t.split(":", 1)[1] for t in tags if t.startswith(prefix + ":")]


def to_doc(row: dict) -> dict:
    """Превращает ответ API в документ корпуса"""
    tags = row.get("tags") or []
    card = row.get("cardData") or {}
    description = clean_description(row.get("description"))
    free_tags = [t for t in tags if ":" not in t and t not in ("region",)]
    pretty = card.get("pretty_name")
    return {
        "doc_id": row["id"],
        "title": pretty
        if isinstance(pretty, str) and pretty
        else row["id"].split("/")[-1],
        "description": description,
        "tasks": tag_values(tags, "task_categories"),
        "languages": tag_values(tags, "language"),
        "license": (tag_values(tags, "license") or [""])[0],
        "size": (tag_values(tags, "size_categories") or [""])[0],
        "modalities": tag_values(tags, "modality"),
        "keywords": free_tags[:12],
        "downloads": row.get("downloads", 0),
        "likes": row.get("likes", 0),
        "created": (row.get("createdAt") or "")[:10],
        "gated": bool(row.get("gated")),
    }


def is_good(doc: dict) -> bool:
    """Фильтр качества: длина описания и отсутствие шаблонного текста"""
    lowered = doc["description"].lower()
    if len(doc["description"].split()) < MIN_WORDS:
        return False
    return not any(marker in lowered for marker in BOILERPLATE)


def build_corpus(rows: list[dict]) -> list[dict]:
    """Фильтрует, убирает дубли описаний (оставляет самый скачиваемый) и обрезает до MAX_DOCS"""
    docs = [to_doc(r) for r in rows if not r.get("private") and not r.get("disabled")]
    docs = [d for d in docs if is_good(d)]
    docs.sort(key=lambda d: (-d["downloads"], d["doc_id"]))
    seen, unique = set(), []
    for doc in docs:
        key = doc["description"].lower()[:300]
        if key in seen:
            continue
        seen.add(key)
        unique.append(doc)
    return unique[:MAX_DOCS]


def write_jsonl_gz(path: Path, rows: list[dict]) -> None:
    """Пишет jsonl.gz"""
    with gzip.open(path, "wt", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def read_jsonl_gz(path: Path) -> list[dict]:
    """Читает jsonl.gz"""
    with gzip.open(path, "rt", encoding="utf-8") as f:
        return [json.loads(line) for line in f]


def main(refresh: bool = False) -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    if refresh:
        RAW_PATH.unlink(missing_ok=True)
    if RAW_PATH.exists():
        rows = read_jsonl_gz(RAW_PATH)
        log.info("сырые ответы из кэша: %d", len(rows))
    else:
        rows = fetch_pages(API_PAGES)
        write_jsonl_gz(RAW_PATH, rows)
    corpus = build_corpus(rows)
    write_jsonl_gz(CORPUS_PATH, corpus)
    log.info(
        "датасетов в выдаче API: %d, в корпусе после фильтров: %d",
        len(rows),
        len(corpus),
    )


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh", action="store_true", help="заново скачать карточки с API HF"
    )
    main(parser.parse_args().refresh)
