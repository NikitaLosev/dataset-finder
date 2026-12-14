"""Большой корпус для масштабного эксперимента: 500K карточек каталога HF

Запуск: python -m finder.ingest_large
Первые 15K документов совпадают с основным корпусом и идут в том же порядке,
дальше добавляются следующие датасеты по скачиваниям без фильтра качества.
Так большой корпус это основной корпус плюс реалистичный шум каталога
"""

import gzip
import json
import logging
import time

import requests

from finder.config import (
    API_URL,
    CORPUS_LARGE_PATH,
    CORPUS_PATH,
    LARGE_DOCS,
    LARGE_STREAM_PATH,
)
from finder.ingest import read_jsonl_gz, to_doc, write_jsonl_gz

log = logging.getLogger(__name__)


# region загрузка
def get_page(url: str) -> requests.Response:
    """Одна страница API с повторами и паузой при лимите запросов"""
    last_error = None
    for attempt in range(8):
        try:
            response = requests.get(url, timeout=120)
        except requests.RequestException as error:
            log.warning("ошибка сети %s, повтор", error)
            last_error = error
            time.sleep(10 * (attempt + 1))
            continue
        if response.status_code == 200:
            return response
        last_error = requests.HTTPError(f"HTTP {response.status_code}")
        time.sleep(30 if response.status_code == 429 else 5 * (attempt + 1))
    raise RuntimeError(f"не удалось скачать {url}") from last_error


def fetch_stream(target: int) -> int:
    """Качает каталог по курсору и сразу пишет компактные документы в поток"""
    url = f"{API_URL}?limit=1000&full=true&sort=downloads&direction=-1"
    seen = set()
    LARGE_STREAM_PATH.parent.mkdir(parents=True, exist_ok=True)
    with gzip.open(LARGE_STREAM_PATH, "wt", encoding="utf-8") as f:
        page = 0
        while url and len(seen) < target:
            response = get_page(url)
            for row in response.json():
                if row.get("private") or row.get("disabled") or row["id"] in seen:
                    continue
                seen.add(row["id"])
                f.write(json.dumps(to_doc(row), ensure_ascii=False) + "\n")
            page += 1
            if page % 20 == 0:
                log.info("страница %d: документов %d", page, len(seen))
            next_link = response.links.get("next")
            url = next_link["url"] if next_link else None
    return len(seen)


# endregion


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    base = read_jsonl_gz(CORPUS_PATH)
    if not LARGE_STREAM_PATH.exists():
        fetch_stream(LARGE_DOCS + len(base))
    base_ids = {d["doc_id"] for d in base}
    extra = []
    with gzip.open(LARGE_STREAM_PATH, "rt", encoding="utf-8") as f:
        for line in f:
            doc = json.loads(line)
            if doc["doc_id"] not in base_ids:
                extra.append(doc)
            if len(base) + len(extra) >= LARGE_DOCS:
                break
    corpus = base + extra
    if len(corpus) < LARGE_DOCS:
        # недокачанный поток после обрыва: без проверки корпус молча станет меньше
        raise ValueError(
            f"в {LARGE_STREAM_PATH} только {len(corpus)} документов из {LARGE_DOCS}, удалите файл и скачайте заново"
        )
    write_jsonl_gz(CORPUS_LARGE_PATH, corpus)
    empty = sum(1 for d in extra if not d["description"])
    log.info(
        "большой корпус: %d документов, из них %d из основного, %d без описания",
        len(corpus),
        len(base),
        empty,
    )


if __name__ == "__main__":
    main()
