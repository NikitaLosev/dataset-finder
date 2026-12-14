"""Одна команда: пересобрать индексы и все таблицы с нуля

python -m finder.reproduce            корпус и метки из репозитория, все остальное пересчитывается
python -m finder.reproduce --refresh  дополнительно заново скачать карточки с HF (числа изменятся: API живой)

Эксперимент на 500K карточек запускается отдельно и в эту команду не входит:
он требует python -m finder.ingest_large и около часа на эмбеддинги
"""

import argparse
import logging
import random

import numpy as np
import torch

from finder.config import CORPUS_PATH, RAW_PATH, SEED

log = logging.getLogger(__name__)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--refresh", action="store_true", help="заново скачать корпус с API HF"
    )
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    random.seed(SEED)
    np.random.seed(SEED)
    torch.manual_seed(SEED)

    from finder import ann_eval, evaluate, ingest, plots, runs

    if args.refresh:
        RAW_PATH.unlink(missing_ok=True)
    if args.refresh or not CORPUS_PATH.exists():
        log.info("== 1. корпус")
        ingest.main()
    log.info(
        "== 2. индексы и прогон всех систем: v1 (заранее) и v2 (после разбора ошибок)"
    )
    runs.main("v1")
    runs.main("v2")
    log.info("== 3. qrels из меток судей, метрики, абляции, значимость")
    evaluate.main()
    log.info("== 4. ANN: recall / работа / память")
    ann_eval.main()
    log.info("== 5. графики для README и демо")
    plots.main()
    log.info(
        "готово: results/report.md, results/results.json, results/ann.json, results/plots/; "
        "демо: python app.py"
    )


if __name__ == "__main__":
    main()
