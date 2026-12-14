"""Демостенд Dataset Finder: поиск, сравнение шагов, метрики, ANN, судьи, мониторинг

Запуск: python app.py, затем открыть http://127.0.0.1:7860
"""

import html
import json
import logging
import os
import re
import sqlite3
from collections import Counter
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import gradio as gr
import matplotlib

matplotlib.use("Agg")
import pandas as pd
from matplotlib.figure import Figure

from finder.config import LOG_DB_PATH, RESULTS_DIR
from finder.engine import SYSTEMS, Engine
from finder.metrics import ndcg_at_k
from finder.plots import (
    plot_ann,
    plot_depth,
    plot_kappa,
    plot_main,
    plot_per_query,
    plot_scale,
)
from finder.text import language_names, ranked_language_names

log = logging.getLogger(__name__)


# Колонки таблиц метрик и подписи к ним; judged@10 во всех строках 1, поэтому не показываем
METRIC_NAMES = {
    "nDCG@10": "nDCG@10",
    "MAP": "MAP",
    "MAP(2)": "MAP, метка 2",
    "MRR": "MRR",
    "R@50": "полнота@50",
    "latency_ms": "мс",
}
# Системы вне трех шагов: русские имена для таблиц метрик
EXTRA_NAMES = {"bm25_ce": "Отдельно: Шаг 1 + перепроверка нейросетью"}
# Колонки таблиц ANN по-русски
ANN_NAMES = {
    "nprobe": "групп просмотрено",
    "scanned": "векторов проверено",
    "ms": "мс",
    "same_top10_as_exact": "топ-10 совпал с точным",
    "m": "m",
    "k": "k",
    "stored_bytes_per_vector": "байт на вектор",
    "packed_bytes_per_vector": "байт на вектор, упаковано",
    "compression": "сжатие, раз",
    "build_s": "сборка, с",
    "real recall@10 shortlist 0": "recall@10, 30 запросов, без перепроверки",
    "real recall@10 shortlist 200": "recall@10, 30 запросов, перепроверка 200",
    "pseudo recall@10 shortlist 0": "recall@10, псевдозапросы, без перепроверки",
    "pseudo recall@10 shortlist 200": "recall@10, псевдозапросы, перепроверка 200",
}
# Короткие имена систем в колонке "сравнение" таблиц проверок
SHORT_NAMES = {
    "bm25": "шаг 1",
    "rrf": "шаг 2",
    "final": "шаг 3",
    "dense": "только смысл",
    "bm25_ce": "шаг 1 + перепроверка",
    "final_interp": "итог + шаг 2",
    "convex": "convex 0,5",
}
TEST_NAMES = {
    "metric": "метрика",
    "comparison": "сравнение",
    "mean diff": "разница",
    "CI low": "95% CI от",
    "CI high": "95% CI до",
    "randomization p": "p",
    "Holm p": "p с поправкой Холма",
    "wins": "лучше",
    "losses": "хуже",
    "ties": "вровень",
}
QUERY_TYPES = {
    "need": "описание потребности",
    "domain": "домен",
    "task+language": "задача + язык",
    "constraint": "ограничение по лицензии",
    "by-example": "поиск по образцу",
}
# Причины провалов из разбора ошибок в README
ERROR_CAUSES = {
    "q02": "в корпусе нет чисто русского NER-датасета, наверху англоязычные NER; "
    "в тексте v1 у multinerd остались первые 8 кодов языков в порядке тегов HF, "
    "и Russian терялся",
    "q25": 'реранкер поймал "chat + fine-tuning" и проигнорировал "Chinese": '
    "наверху чатовые SFT-датасеты на других языках, BAAI/COIG уходит с 4 места RRF на 16",
    "q30": "реранкер ставит наверх бенчмарки галлюцинаций для видео- и мультимодальных "
    "моделей, модальность для cross-encoder не ограничение",
    "q10": "реранкер поднимает SWE-bench (задачи по репозиториям, метка 1) и опускает обе "
    "копии mbpp; BM25 здесь лучше всех систем",
    "q01": 'реранкер поднимает узкий WebTerminal по совпадению слов "filtered" и "web", '
    "размер и назначение корпуса не учитывает",
}
COMPARE = ["bm25", "rrf", "final"]
TOP_N = 10
# Первые три: строки 3, 7 и 13 отсортированного файла запросов, их разбираем
# в презентации; у всех шести есть оценки судей, демо считает по ним nDCG@10
EXAMPLES = [
    "math word problems with step-by-step solutions for training reasoning",
    "text-to-SQL questions paired with database schemas",
    "scanned receipts and invoices for document OCR and key information extraction",
    "Russian named entity recognition",
    "preference pairs chosen rejected for DPO alignment",
    "emotion recognition from speech audio",
]
N_DEFENSE = 3
# Палитра Hugging Face Hub: желтый акцент, оранжевая кнопка, графитовый текст
THEME = gr.themes.Soft(
    primary_hue=gr.themes.colors.amber,
    secondary_hue=gr.themes.colors.orange,
    neutral_hue=gr.themes.colors.gray,
    # шрифты объектами: строку в списке Gradio 6 не умеет сравнивать со своей темой
    font=[gr.themes.GoogleFont("Inter"), gr.themes.LocalFont("Arial")],
    font_mono=[gr.themes.GoogleFont("IBM Plex Mono"), gr.themes.LocalFont("Menlo")],
)
# Макет из Claude Design: желтый #FFD21E, оранжевый #FF9D00, графит #0B0F19, фон #FAFAF7
CSS = """
body, .gradio-container { background: #FAFAF7 !important; }
.gradio-container { max-width: 1240px !important; margin: 0 auto !important; }
footer { display: none !important; }
#search-row { background: #FFFFFF; border: 1px solid #E5E7EB; border-radius: 16px;
  padding: 8px; box-shadow: 0 1px 2px rgba(0,0,0,0.04); align-items: center; }
#search-row textarea { font-size: 18px !important; border: none !important;
  box-shadow: none !important; background: transparent !important; }
#search-btn { background: #FF9D00 !important; color: #0B0F19 !important; font-weight: 700;
  font-size: 16px; border-radius: 12px !important; min-height: 48px; }
.chips { gap: 8px !important; align-items: center; flex-wrap: wrap !important; }
.chip { flex: 0 0 auto !important; min-width: 0 !important; border: 1px solid #E5E7EB !important;
  background: #FFFFFF !important; border-radius: 999px !important; font-family: 'IBM Plex Mono', monospace !important;
  font-size: 13px !important; font-weight: 400 !important; padding: 6px 14px !important; }
.chip-defense { border-color: #FF9D00 !important; }
.chip:hover { border-color: #FF9D00 !important; background: #FFF7E0 !important; }
.df-col { align-items: stretch; }
.df-section a { color: #B45309; }
#steps-box > button { font-size: 16px !important; font-weight: 700 !important; }
.top-tabs > div > button { font-size: 16px !important; font-weight: 600 !important; }
#intro-box > button { font-size: 15px !important; font-weight: 600 !important; }
"""
CARD_STYLE = (
    "background:#FFFFFF;border:1px solid #ECEAE3;border-radius:16px;padding:20px"
)
DARK_STYLE = "background:#0B0F19;color:#FFFFFF;border-radius:16px;padding:20px"
GRID_STYLE = (
    "display:grid;grid-template-columns:repeat(auto-fit,minmax(240px,1fr));gap:16px"
)
KICKER_STYLE = "font-size:13px;font-weight:700;color:#B45309"
PILL_STYLE = "font-size:12px;padding:4px 10px;border-radius:999px;white-space:nowrap;flex:0 0 auto"
H2_STYLE = "margin:0 0 4px;font-size:24px;font-weight:700;color:#0B0F19"
LEAD_STYLE = "margin:0 0 16px;font-size:15px;line-height:1.5;color:#4B5563"
MONO = "font-family:'IBM Plex Mono',monospace"
# Подписи к меткам консенсуса судей: цифра и смысл словами
LABELS = {
    2: ("2 подходит", "#DCFCE7", "#166534"),
    1: ("1 частично", "#FEF3C7", "#92400E"),
    0: ("0 не подходит", "#FEE2E2", "#991B1B"),
}
# Шаги поиска: номер, название, техническое имя мелким шрифтом, что делает словами.
# Одни и те же названия на главной, в колонках, во вкладках и в журнале
STEPS = {
    "bm25": (
        "Шаг 1",
        "Поиск по словам",
        "BM25",
        "Находит карточки, где встречаются слова запроса",
    ),
    "rrf": (
        "Шаг 2",
        "Слова + смысл",
        "MiniLM + слияние RRF",
        "Нейросеть MiniLM ищет похожие по смыслу карточки, даже без общих слов. "
        "Ее список сливается со списком шага 1",
    ),
    "final": (
        "Шаг 3, итог",
        "Перепроверка нейросетью",
        "cross-encoder",
        "Вторая нейросеть читает запрос вместе с карточкой и переставляет 50 лучших",
    ),
    "dense": (
        "Отдельно",
        "Только смысл",
        "MiniLM, точный перебор",
        "Поиск только по смыслу, совпадение слов не нужно",
    ),
    "final_interp": (
        "Разведочная версия",
        "Итог + шаг 2",
        "повторное слияние RRF",
        "Список шага 3 и список шага 2 снова слиты в один",
    ),
}
SNIPPET_CHARS = 170
ANSWER_SNIPPET_CHARS = 260
# Заголовок, склеенный с текстом при чистке markdown: "DescriptionThe ...",
# "Dataset Card for X Dataset Summary The ..."
CARD_HEADING = re.compile(
    r"^(?:Dataset Card for \S+(?: \S+){0,4}? )?(?:Dataset )?(?:Summary|Description)\s*(?=[A-Z])"
)
NO_FILTER_MATCH = "Ничего не нашлось с такими фильтрами"
NO_WORD_MATCH = (
    "Ни одного слова запроса нет в индексе. Корпус и модели англоязычные, "
    "пишите запрос по-английски"
)
NO_RESULTS = "Результатов пока нет: запустите `python -m finder.reproduce`"

# отдельный журнал, например для скриншотов на втором порту; по умолчанию общий
LOG_DB = Path(os.environ.get("DF_LOG_DB", LOG_DB_PATH))
_engine: Engine | None = None
_doc_languages: dict[str, set[str]] | None = None
labels_by_text: dict[str, dict[str, int]] = {}
# медиана полного времени запроса по 30 запросам на тексте карточек v2, по которому
# ищет демо; заполняется в build
latency_ms: dict[str, float] = {}
# главная таблица v1 по системам для пояснения под ответом, заполняется в build
main_metrics: dict[str, dict] = {}


@dataclass(frozen=True)
class StepResult:
    """Выдача одного шага на один запрос"""

    query: str
    system: str
    docs: list[dict]
    ms: float
    qrel: dict[str, int] | None
    ndcg: float | None
    empty: str


def ru(x: float, spec: str = ",.3f") -> str:
    """Число для русской прозы: разряды через пробел, десятичная запятая"""
    return format(x, spec).replace(",", " ").replace(".", ",")


def step_name(system: str) -> str:
    """Короткое имя шага для таблиц и переключателей: "Шаг 1: Поиск по словам" """
    step, title, *_ = STEPS[system]
    return f"{step}: {title}"


def get_engine() -> Engine:
    """Ленивая инициализация поискового движка, чтобы импорт app не грузил модели"""
    global _engine, _doc_languages
    if _engine is None:
        _engine = Engine(with_alt=False, with_ablation_index=False)
        _doc_languages = {
            d["doc_id"]: set(language_names(d["languages"])) for d in _engine.docs
        }
    return _engine


def get_doc_languages() -> dict[str, set[str]]:
    """Кэш множеств названий языков по doc_id"""
    get_engine()
    return _doc_languages


# region Журнал запросов (SQLite)
def db() -> sqlite3.Connection:
    """Соединение с журналом запросов"""
    LOG_DB.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(LOG_DB)
    conn.execute(
        "create table if not exists queries (ts text, query text, system text, n_results integer, "
        "total_ms real, encode_ms real, bm25_ms real, dense_ms real, fusion_ms real, rerank_ms real)"
    )
    return conn


def log_query(
    query: str, system: str, n_results: int, timings: dict[str, float]
) -> None:
    """Пишет запрос и время стадий в журнал"""
    with closing(db()) as conn, conn:
        conn.execute(
            "insert into queries values (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (
                datetime.now().isoformat(timespec="seconds"),
                query,
                system,
                n_results,
                sum(timings.values()),
                timings.get("encode_query", 0.0),
                timings.get("bm25", 0.0),
                timings.get("dense", 0.0),
                timings.get("fusion", 0.0),
                timings.get("rerank", 0.0),
            ),
        )


# endregion


# region Поиск
def passes(
    doc: dict,
    languages: set[str] | None,
    tasks: set[str] | None,
    licenses: set[str] | None,
    modalities: set[str] | None,
    strict_modality: bool = False,
) -> bool:
    """Фильтры по тегам: пустой фильтр пропускает все"""
    doc_langs = get_doc_languages()
    if languages and not doc_langs[doc["doc_id"]] & languages:
        return False
    if tasks and not set(doc["tasks"]) & tasks:
        return False
    if modalities:
        doc_mods = set(doc["modalities"])
        matched = (
            bool(doc_mods) and doc_mods <= modalities
            if strict_modality
            else bool(doc_mods & modalities)
        )
        if not matched:
            return False
    return not licenses or doc["license"] in licenses


def run(
    query: str,
    system: str,
    languages: list[str] | None,
    tasks: list[str] | None,
    licenses: list[str] | None,
    modalities: list[str] | None,
    strict_modality: bool = False,
) -> tuple[list[dict], dict[str, float]]:
    """Выдача системы с предфильтром по всему корпусу и холодным замером времени"""
    eng = get_engine()
    keep = None
    if languages or tasks or licenses or modalities:
        wanted = (
            set(languages or []),
            set(tasks or []),
            set(licenses or []),
            set(modalities or []),
        )

        def keep(doc_id: str) -> bool:
            return passes(eng.by_id[doc_id], *wanted, strict_modality)

    ranking, timings = eng.search(query, system, keep=keep, use_cache=False)
    return [eng.by_id[d] for d, _ in ranking[:TOP_N]], timings


def run_step(
    query: str,
    system: str,
    languages: list[str] | None,
    tasks: list[str] | None,
    licenses: list[str] | None,
    modalities: list[str] | None,
    strict_modality: bool = False,
) -> StepResult:
    """Запрос -> выдача шага, запись в журнал и nDCG@10, если у запроса есть оценки"""
    docs, timings = run(
        query, system, languages, tasks, licenses, modalities, strict_modality
    )
    log_query(query, system, len(docs), timings)
    qrel = labels_by_text.get(query.strip().lower())
    has_filters = bool(languages or tasks or licenses or modalities)
    ndcg = None
    if qrel is not None and not has_filters:
        ndcg = ndcg_at_k([d["doc_id"] for d in docs], qrel)
    empty = ""
    if not docs:
        has_words = bool(get_engine().index.tokenizer(query))
        empty = NO_FILTER_MATCH if has_words and has_filters else NO_WORD_MATCH
    return StepResult(query, system, docs, sum(timings.values()), qrel, ndcg, empty)


def pill(text: str, style: str, title: str = "") -> str:
    """HTML-плашка с подсказкой при наведении"""
    return (
        f'<span title="{html.escape(title)}" style="{PILL_STYLE};{style}">'
        f"{html.escape(text)}</span>"
    )


def label_badge(label: int | None) -> str:
    """Метка консенсуса судей словами; None: пары нет в размеченном пуле"""
    if label is None:
        return pill("нет оценки", "background:#F3F4F6;color:#6B7280;font-size:11px")
    text, bg, fg = LABELS[label]
    return pill(text, f"background:{bg};color:{fg};font-weight:600;font-size:11px")


def doc_badge(res: StepResult, doc: dict) -> str:
    """Значок оценки судей у карточки; у запросов без оценок значка нет"""
    if res.qrel is None:
        return ""
    return label_badge(res.qrel.get(doc["doc_id"]))


def doc_tags(doc: dict) -> str:
    """Задачи, главные языки, модальности и лицензия одной строкой"""
    tags = [
        *doc["tasks"][:2],
        *ranked_language_names(doc["languages"], get_engine().language_rank, 3),
        *doc["modalities"][:2],
        *([doc["license"]] if doc["license"] else []),
    ]
    return html.escape(" · ".join(tags))


def snippet(doc: dict, n_chars: int) -> str:
    """Начало описания без склеенного заголовка карточки, обрезанное до n_chars"""
    text = CARD_HEADING.sub("", doc["description"])
    cut = text[:n_chars] + ("..." if len(text) > n_chars else "")
    return html.escape(cut)


def time_pill(res: StepResult) -> str:
    """Медиана времени шага; одиночный замер этого запуска только в подсказке"""
    if res.system not in latency_ms:
        return pill(f"{ru(res.ms, '.0f')} мс", "background:#F3F4F6;color:#0B0F19")
    return pill(
        f"{ru(latency_ms[res.system], '.0f')} мс",
        "background:#F3F4F6;color:#0B0F19",
        "медиана времени поиска по 30 тестовым запросам, с начала запроса; "
        f"этот запуск без прогрева: {ru(res.ms, '.0f')} мс",
    )


def ndcg_pill(res: StepResult) -> str:
    """nDCG@10 этого запроса, если он из 30 тестовых и фильтры выключены"""
    if res.ndcg is None:
        return ""
    return pill(
        f"nDCG@10 {ru(res.ndcg, '.2f')}",
        "background:#0B0F19;color:#FFD21E;font-weight:600",
        "качество первых 10 результатов этого запроса по оценкам судей, от 0 до 1",
    )


def empty_html(text: str) -> str:
    """Сообщение вместо пустой выдачи"""
    return f'<div style="font-size:14px;color:#6B7280;padding:12px 0">{text}</div>'


def answer_card(rank: int, doc: dict, badge: str) -> str:
    """Крупная карточка ответа: место, название со ссылкой, описание, теги"""
    url = f"https://huggingface.co/datasets/{doc['doc_id']}"
    return (
        f'<div style="{CARD_STYLE};padding:16px 18px;display:flex;flex-direction:column;gap:6px">'
        '<div style="display:flex;justify-content:space-between;gap:10px;align-items:flex-start">'
        f'<a href="{url}" target="_blank" style="display:flex;gap:10px;min-width:0;'
        'color:#0B0F19;text-decoration:none">'
        '<span style="flex:0 0 28px;height:28px;border-radius:8px;background:#FFD21E;'
        "font-weight:800;font-size:14px;display:flex;align-items:center;"
        f'justify-content:center">{rank}</span>'
        f'<span style="{MONO};font-size:15px;font-weight:600;line-height:28px;'
        f'overflow-wrap:anywhere">{html.escape(doc["doc_id"])}</span></a>{badge}</div>'
        '<div style="font-size:14px;line-height:1.5;color:#374151">'
        f"{snippet(doc, ANSWER_SNIPPET_CHARS)}</div>"
        f'<div style="font-size:12px;color:#6B7280">{doc_tags(doc)}</div>'
        f'<div style="font-size:12px;color:#6B7280">скачиваний {ru(doc["downloads"], ",")} · '
        f'<a href="{url}" target="_blank" style="color:#B45309">открыть на Hugging Face</a>'
        "</div></div>"
    )


def lost_top_note(steps: list[StepResult]) -> str:
    """Строка у ответа, если на этом запросе более ранний шаг дал nDCG@10 выше итога"""
    final = steps[-1]
    best = max(steps[:-1], key=lambda r: r.ndcg or 0.0)
    if final.ndcg is None or best.ndcg is None or best.ndcg <= final.ndcg:
        return ""
    step = STEPS[best.system][0]
    text = f"{step} на этом запросе дал nDCG@10 {ru(best.ndcg, '.2f')}, выше итога"
    if main_metrics:
        bm25, rrf, final_avg = (main_metrics[s] for s in COMPARE)
        text += (
            ". В среднем по 30 запросам первая страница у шагов одинакова "
            f"({ru(final_avg['nDCG@10'], '.2f')}), а глубже в списке шаги 2 и 3 лучше: "
            f"MAP {ru(bm25['MAP'], '.2f')} -> {ru(rrf['MAP'], '.2f')} -> "
            f"{ru(final_avg['MAP'], '.2f')}"
        )
    return (
        '<div style="font-size:14px;line-height:1.5;color:#4B5563;margin-top:8px">'
        f"{text}</div>"
    )


def answer_html(res: StepResult, note: str = "") -> str:
    """Ответ продукта: итоговый список шага 3 крупными карточками"""
    if res.empty:
        body = empty_html(res.empty)
    else:
        cards = "".join(
            answer_card(i, d, doc_badge(res, d)) for i, d in enumerate(res.docs, 1)
        )
        body = (
            '<div style="display:grid;grid-template-columns:repeat(auto-fit,'
            f'minmax(440px,1fr));gap:12px;margin-top:12px">{cards}</div>'
        )
    return (
        '<section style="text-align:left;margin-top:4px">'
        '<div style="display:flex;flex-wrap:wrap;justify-content:space-between;'
        'align-items:flex-end;gap:12px">'
        f'<div><div style="{KICKER_STYLE}">Ответ</div>'
        f'<h2 style="{H2_STYLE}">Самые подходящие датасеты</h2>'
        '<div style="font-size:14px;color:#6B7280">Сверху самые подходящие. '
        "Название ведет на страницу датасета на Hugging Face</div></div>"
        f'<div style="display:flex;gap:6px">{time_pill(res)}{ndcg_pill(res)}</div>'
        f"</div>{note}{legend_html()}{body}</section>"
    )


def step_card(rank: int, doc: dict, badge: str, scores: dict[str, float]) -> str:
    """Компактная карточка в колонке шага, внутренние баллы моделей под раскрывашкой"""
    url = f"https://huggingface.co/datasets/{doc['doc_id']}"
    score_line = (
        f"BM25 {ru(scores.get('bm25', 0), '.2f')} · косинус MiniLM "
        f"{ru(scores.get('cosine', 0))} · cross-encoder {ru(scores.get('ce_logit', 0), '.2f')}"
    )
    return (
        '<div style="border:1px solid #F0EEE8;border-radius:12px;padding:10px 12px;'
        'margin-top:8px;background:#FFFFFF">'
        '<div style="display:flex;justify-content:space-between;gap:8px;align-items:baseline">'
        f'<a href="{url}" target="_blank" style="{MONO};'
        "display:flex;gap:6px;flex:1;min-width:0;text-align:left;font-size:13px;"
        'font-weight:500;color:#0B0F19;text-decoration:none">'
        f'<span style="color:#9CA3AF;flex:0 0 auto">{rank}.</span>'
        f'<span style="min-width:0;overflow-wrap:anywhere">{html.escape(doc["doc_id"])}</span></a>'
        f"{badge}</div>"
        f'<div style="font-size:12px;color:#6B7280;margin-top:4px">{doc_tags(doc)}</div>'
        f'<div style="font-size:13px;color:#374151;line-height:1.45;margin-top:4px">'
        f"{snippet(doc, SNIPPET_CHARS)}</div>"
        '<details style="font-size:11px;color:#6B7280;margin-top:4px">'
        '<summary style="cursor:pointer">внутренние баллы (для отладки)</summary>'
        f"{score_line}<br>Чем больше, тем выше карточка в своем шаге. Между моделями "
        "баллы не сравниваются</details></div>"
    )


def step_column_html(res: StepResult) -> str:
    """Колонка одного шага: номер, название, что делает, время, nDCG@10, карточки"""
    step, title, tech, what = STEPS[res.system]
    ids = [d["doc_id"] for d in res.docs]
    scores = get_engine().explain(res.query, ids) if ids else {}
    body = "".join(
        step_card(i, d, doc_badge(res, d), scores[d["doc_id"]])
        for i, d in enumerate(res.docs, 1)
    )
    return (
        f'<section style="{CARD_STYLE};padding:16px;text-align:left">'
        f'<div style="{KICKER_STYLE}">{step}</div>'
        f'<div style="font-size:18px;font-weight:700;color:#0B0F19;margin:2px 0 0">{title}</div>'
        f'<div style="font-size:12px;color:#9CA3AF;margin-bottom:4px">{tech}</div>'
        f'<div style="font-size:13px;color:#6B7280;line-height:1.4;min-height:36px">{what}</div>'
        f'<div style="display:flex;gap:6px;flex-wrap:wrap;margin:10px 0 4px">'
        f"{time_pill(res)}{ndcg_pill(res)}</div>"
        f"{body or empty_html(res.empty)}</section>"
    )


def search_one(
    query: str,
    system: str,
    languages: list[str] | None,
    tasks: list[str] | None,
    licenses: list[str] | None,
    modalities: list[str] | None,
    strict_modality: bool = False,
) -> str:
    """Вкладка "Каждый шаг отдельно": выдача одной системы"""
    if not query.strip():
        return "<i>введите запрос в строку поиска вверху</i>"
    res = run_step(
        query, system, languages, tasks, licenses, modalities, strict_modality
    )
    return step_column_html(res)


def search_view(
    query: str,
    languages: list[str] | None,
    tasks: list[str] | None,
    licenses: list[str] | None,
    modalities: list[str] | None,
    strict_modality: bool = False,
) -> list:
    """Ответ шага 3, три колонки шагов, показ блока выдачи и переход на вкладку поиска.

    Заголовок прячется, а блок "как работает" сворачивается после поиска,
    чтобы ответ был на первом экране
    """
    searched = bool(query.strip())
    if searched:
        steps = [
            run_step(query, s, languages, tasks, licenses, modalities, strict_modality)
            for s in COMPARE
        ]
        answer = answer_html(steps[-1], lost_top_note(steps))
        outs = [answer, *(step_column_html(r) for r in steps)]
    else:
        outs = [""] * (len(COMPARE) + 1)
    return [
        *outs,
        gr.Column(visible=searched),
        gr.Tabs(selected="search"),
        gr.HTML(visible=not searched),
        gr.Accordion(open=not searched),
    ]


# endregion


# region Блоки страницы для первого знакомства
def section(title: str, lead: str, body: str, anchor: str = "") -> str:
    """Секция страницы: заголовок, одна строка пояснения, содержимое"""
    anchor_attr = f' id="{anchor}"' if anchor else ""
    return (
        f'<div class="df-section"{anchor_attr} style="margin:28px 0 8px">'
        f'<h2 style="{H2_STYLE}">{title}</h2><p style="{LEAD_STYLE}">{lead}</p>{body}</div>'
    )


def header_html(n_docs: int) -> str:
    """Шапка: логотип, название, размер корпуса, ссылки на блоки объяснений"""
    n = ru(n_docs, ",").replace(" ", "&nbsp;")
    return f"""
<div class="df-section" style="color:#0B0F19">
  <div style="display:flex;flex-wrap:wrap;align-items:center;justify-content:space-between;gap:16px;padding:6px 0 18px;border-bottom:1px solid #ECEAE3">
    <div style="display:flex;align-items:center;gap:12px">
      <div style="width:40px;height:40px;border-radius:12px;background:#FFD21E;display:flex;align-items:center;justify-content:center;font-weight:800;font-size:16px">DF</div>
      <div style="font-weight:700;font-size:18px">Dataset Finder</div>
      <span style="{PILL_STYLE};background:#F3F4F6;color:#4B5563">учебный проект · {n} карточек Hugging Face</span>
    </div>
    <div style="display:flex;gap:20px;font-size:14px">
      <a href="#how">Как это работает</a><a href="#numbers">Насколько хорошо ищет</a>
    </div>
  </div>
</div>"""


def hero_html(n_docs: int) -> str:
    """Заголовок и одна строка о том, что делает продукт"""
    n = ru(n_docs, ",").replace(" ", "&nbsp;")
    return f"""
<div style="color:#0B0F19">
  <h1 style="margin:32px 0 12px;font-size:44px;line-height:1.1;font-weight:800;letter-spacing:-0.02em;max-width:820px">Опишите задачу словами, а мы найдем подходящий датасет</h1>
  <p style="margin:0 0 8px;font-size:18px;line-height:1.5;color:#4B5563;max-width:780px">Ищем по описаниям (карточкам) {n} датасетов Hugging Face и показываем 10 самых подходящих. Пишите по-английски: задача, язык, тип данных</p>
</div>"""


def chips_label(text: str) -> str:
    """Подпись над рядом примеров"""
    return f'<div style="font-size:13px;color:#6B7280;margin-top:6px">{text}</div>'


def how_html(results: dict, e2e: dict | None) -> str:
    """Три шага поиска простыми словами: время готовности каждого шага и всего ответа"""
    lat = results["latency_v2"]
    cards = "".join(
        f'<div style="{CARD_STYLE}"><div style="{KICKER_STYLE}">'
        f"{STEPS[s][0]} · готово через {ru(lat[s]['total_ms'], '.0f')} мс</div>"
        f'<div style="font-size:18px;font-weight:700;margin:6px 0 0">{STEPS[s][1]}</div>'
        f'<div style="font-size:12px;color:#9CA3AF;margin-bottom:6px">{STEPS[s][2]}</div>'
        f'<div style="font-size:14px;line-height:1.5;color:#4B5563">{STEPS[s][3]}</div></div>'
        for s in COMPARE
    )
    lead = (
        "Время считается с начала запроса, медиана по 30 тестовым запросам на ноутбуке. "
        f"Почти все время уходит на шаг 3: {ru(lat['final']['rerank_ms'], '.0f')} мс"
    )
    if e2e:
        full = e2e["compare_three_stages"]
        lead += (
            ". Весь ответ страницы с тремя колонками сервер отдает за "
            f"{ru(full['median_ms'], '.0f')} мс (медиана, 95% ответов быстрее "
            f"{ru(full['p95_ms'], '.0f')} мс)"
        )
    return section(
        "Как это работает: три шага",
        lead,
        f'<div style="{GRID_STYLE}">{cards}</div>',
        "how",
    )


def numbers_html(results: dict) -> str:
    """Главные цифры качества на темных карточках: первая страница, весь список, разметка"""
    main = {r["system"]: r for r in results["main_table"]}
    sig = {(t["metric"], t["comparison"]): t for t in results["significance"]}
    ap, step3 = sig["MAP", "final vs bm25"], sig["MAP", "final vs rrf"]
    lat = results["latency_v2"]
    agr = results["agreement"]
    final, rrf, bm25 = main["final"], main["rrf"], main["bm25"]
    cards = [
        (
            ru(final["nDCG@10"], ".2f"),
            "качество первой страницы",
            [
                "nDCG@10: насколько верно упорядочены первые 10 результатов",
                "Случайный порядок тех же карточек: "
                f"{ru(results['pool_floor']['random_pool_ndcg@10'], '.2f')}",
                f"Поиск только по словам: тоже {ru(bm25['nDCG@10'], '.2f')}",
            ],
        ),
        (
            ru(final["MAP"], ".2f"),
            "качество всего списка",
            [
                "MAP: насколько высоко стоят все подходящие карточки",
                "Подходящие карточки из середины списка нейросети поднимают выше: "
                f"{ru(bm25['MAP'], '.2f')} -> {ru(final['MAP'], '.2f')}, лучше на "
                f"{ap['wins']} запросах из {results['n_queries']}, хуже на {ap['losses']} "
                f"(p = {ru(ap['Holm p'])})",
                f"Почти весь прирост дает шаг 2 ({ru(rrf['MAP'], '.2f')} за "
                f"{ru(lat['rrf']['total_ms'], '.0f')} мс). Шаг 3 добавляет "
                f"{ru(step3['mean diff'], '.2f')}, это незначимо, и стоит еще "
                f"{ru(lat['final']['total_ms'] - lat['rrf']['total_ms'], '.0f')} мс",
            ],
        ),
        (
            str(agr["pairs"]),
            "пар запрос-карточка, оцененных судьями",
            [
                "Оценки 0, 1, 2 поставили четыре LLM-судьи",
                "Запросы, правило 0/1/2 и промпт написала команда, каждый участник "
                "вел и проверял своего судью",
                f"Все четверо совпали в {ru(agr['unanimous_share'], '.0%')} пар",
            ],
        ),
    ]
    body = "".join(
        f'<div style="{DARK_STYLE}"><div style="display:flex;align-items:baseline;gap:8px">'
        f'<span style="font-size:34px;font-weight:800;color:#FFD21E">{big}</span>'
        f'<span style="font-size:13px;color:#9CA3AF">{scale}</span></div>'
        f'<div style="font-size:15px;font-weight:600;margin:4px 0 8px;color:#FFFFFF">'
        f"{title}</div>"
        + "".join(
            f'<div style="font-size:13px;line-height:1.5;color:#D1D5DB;margin-top:4px">'
            f"{line}</div>"
            for line in lines
        )
        + "</div>"
        for (big, title, lines), scale in zip(
            cards, ["из 1, больше лучше", "из 1, больше лучше", ""], strict=True
        )
    )
    return section(
        "Насколько хорошо ищет",
        f"Оценка на {results['n_queries']} тестовых запросах, шкала от 0 до 1, больше "
        f"лучше. Первая страница как у поиска по словам ({ru(bm25['nDCG@10'], '.2f')}), "
        f"а весь список лучше: MAP {ru(bm25['MAP'], '.2f')} -> {ru(final['MAP'], '.2f')}",
        f'<div style="{GRID_STYLE}">{body}</div>',
        "numbers",
    )


def legend_html() -> str:
    """Плашка "Как читать" над ответом: что значат значки и когда есть nDCG@10"""
    badges = "".join(label_badge(k) for k in [*LABELS, None])
    return (
        '<div style="display:flex;flex-wrap:wrap;gap:10px;align-items:center;margin-top:12px;'
        "background:#FFF7E0;border:1px solid #FDE68A;border-radius:14px;padding:12px 16px;"
        'font-size:14px;line-height:1.5;color:#0B0F19"><strong>Как читать:</strong>'
        f"<span>значок у карточки: оценка судей</span>{badges}"
        '<span style="color:#6B7280">"нет оценки": карточку судьи не видели. Оценки '
        "есть только у 30 тестовых запросов, включая примеры выше. nDCG@10: качество "
        "первых 10 результатов от 0 до 1. С фильтрами не считается</span></div>"
    )


def steps_note_html(results: dict | None) -> str:
    """Пояснение над колонками шагов: что сравниваем и почему итог может проиграть"""
    text = (
        "Колонки показывают ту же выдачу на трех шагах, слева направо. Ответ выше "
        "совпадает с колонкой шага 3"
    )
    if results:
        main = {r["system"]: r for r in results["main_table"]}
        text += (
            ". По 30 запросам первая страница у шагов одинакова "
            f"({ru(main['final']['nDCG@10'], '.2f')} у всех трех), итог лучше в глубине "
            f"списка (MAP {ru(main['bm25']['MAP'], '.2f')} -> "
            f"{ru(main['final']['MAP'], '.2f')}), а на отдельном запросе может проиграть"
        )
    return (
        '<div style="background:#FFF7E0;border:1px solid #FDE68A;border-radius:14px;'
        f'padding:12px 16px;font-size:14px;line-height:1.5;color:#0B0F19">{text}</div>'
    )


def explainers_html(results: dict) -> str:
    """Три карточки под колонками: nDCG@10, почему итог не всегда лучше, фильтры"""
    main = {r["system"]: r for r in results["main_table"]}
    items = [
        (
            "Что такое nDCG@10",
            "Число от 0 до 1: насколько хорошо упорядочены первые 10 карточек с учетом "
            "оценок судей. 1 значит идеальный порядок. Здесь оценка только этого "
            f"запроса, на главной среднее по {results['n_queries']} запросам",
        ),
        (
            "Почему итоговая колонка не всегда лучше",
            "По 30 запросам первая страница одинакова "
            f"({ru(main['final']['nDCG@10'], '.2f')} у всех трех). Шаги 2 и 3 поднимают "
            "подходящие карточки из середины списка (MAP с "
            f"{ru(main['bm25']['MAP'], '.2f')} до {ru(main['final']['MAP'], '.2f')}), "
            "но на отдельном запросе могут переставить верх хуже",
        ),
        (
            "Фильтры",
            "Язык, задача, лицензия и тип данных отсекают карточки до поиска, поэтому "
            'редкий язык не теряется. Они спрятаны в "Фильтры по тегам" под строкой поиска',
        ),
    ]
    cards = "".join(
        f'<div style="{CARD_STYLE};font-size:14px;line-height:1.5;color:#374151">'
        f'<div style="font-weight:700;color:#0B0F19;margin-bottom:6px">{title}</div>{text}</div>'
        for title, text in items
    )
    return f'<div style="{GRID_STYLE};margin-top:8px">{cards}</div>'


def lead_html(text: str) -> str:
    """Серая плашка "Простыми словами" в начале вкладки с подробными цифрами"""
    return (
        f'<div style="{CARD_STYLE};background:#F3F4F6;border:none;font-size:15px;'
        f'line-height:1.55;color:#0B0F19;margin:8px 0"><div style="{KICKER_STYLE}">'
        f"Простыми словами</div>{text}</div>"
    )


def metrics_lead(results: dict) -> str:
    """Главный вывод вкладки метрик в нескольких коротких предложениях"""
    main = {r["system"]: r for r in results["main_table"]}
    ap = {(t["metric"], t["comparison"]): t for t in results["significance"]}[
        "MAP", "final vs bm25"
    ]
    return lead_html(
        "Первая страница у трех шагов одинакова: nDCG@10 "
        f"{ru(main['final']['nDCG@10'], '.2f')} у всех трех. Выигрыш в глубине списка: "
        f"MAP {ru(main['bm25']['MAP'], '.2f')} у поиска по словам против "
        f"{ru(main['final']['MAP'], '.2f')} у итога, лучше на {ap['wins']} запросах из "
        f"{results['n_queries']}, хуже на {ap['losses']}. p = {ru(ap['Holm p'])} "
        "(с поправкой Холма): такая разница случайно почти не возникает. Почти весь "
        f"прирост дает шаг 2: MAP {ru(main['rrf']['MAP'], '.2f')}. Ниже полные таблицы, "
        "проверки значимости и абляции"
    )


def ann_lead(ann: dict, scale: dict | None) -> str:
    """Что дает свой индекс IVF-PQ и чего это стоит"""
    p, mem = ann["params"], ann["memory_bytes"]
    real = ann["sets"]["real"]
    pq = next(r for r in real["ivf_pq"] if r["nprobe"] == p["nprobe"])
    text = (
        f"Поиск по смыслу идет через свой индекс IVF-PQ: {ru(p['n_docs'], ',')} векторов "
        f"разбиты на {p['nlist']} групп, на запрос просматриваем {p['nprobe']} ближайших "
        f"групп. Индекс находит {ru(pq['recall@10'], '.0%')} того же топ-10, что полный "
        f"перебор. Сжатые коды занимают {ru(mem['index_without_vectors'] / 2**20, '.2f')} "
        f"МБ вместо {ru(mem['float32_vectors'] / 2**20, '.0f')} МБ, но для точности "
        f"{ru(pq['recall@10'], '.0%')} мы перепроверяем {p['shortlist']} кандидатов по "
        "полным векторам, так что сами векторы все равно хранятся. На "
        f"{ru(p['n_docs'], ',')} карточек выигрыш по времени почти незаметен: "
        f"{ru(pq['ms'], '.1f')} мс против {ru(real['flat']['ms'], '.1f')} мс"
    )
    if scale:
        big = scale["scales"][-1]
        big_pq = big["ivf_pq"][str(p["nprobe"])]
        text += (
            f". На {ru(big['n_docs'], ',')} карточек: {ru(big_pq['ms'], '.1f')} мс против "
            f"{ru(big['flat_ms'], '.1f')} мс полного перебора, находит "
            f"{ru(big_pq['recall@10'], '.0%')} топ-10"
        )
    return lead_html(text)


def judges_lead(results: dict) -> str:
    """Кто и как ставил метки и меняются ли выводы при смене судьи, простыми словами"""
    agr = results["agreement"]
    taus = {
        j: v["kendall_tau_vs_consensus"]
        for j, v in results["judge_stability"]["main"]["judges"].items()
    }
    others = [t for j, t in taus.items() if j != "sonnet-5.5"]
    return lead_html(
        "Оценки 0, 1 и 2 ставили четыре LLM-судьи: Claude Fable 5.2, Opus 5.5, "
        "Sonnet 5.5 и Haiku 5.5, каждый в чистом контексте. Команда написала 30 "
        "запросов с описанием, что считать подходящим, правило оценки и промпт судьи. "
        "Каждый участник курировал одного судью: запускал его и проверял файл меток "
        "скриптом scripts/check_labels.py. Команда провела раунды 2 и 3 и измерила "
        f"согласие: все четверо совпали в {ru(agr['unanimous_share'], '.0%')} пар, "
        f"каппа Флейса {ru(agr['fleiss_kappa'], '.2f')}.<br><br>Если считать метрики по "
        "меткам одного судьи, у трех судей порядок систем почти как у консенсуса (тау "
        f"Кендалла {ru(min(others), '.1f')}-{ru(max(others), '.1f')}), у Sonnet итог "
        f"выходит на первое место (тау {ru(taus['sonnet-5.5'], '.1f')}).<br><br>"
        "Оговорка: часть вызовов из-за резервного прокси выполнили предыдущие версии "
        "моделей, opus-5 и sonnet-5. Подробности под таблицами"
    )


def report_intro_html() -> str:
    """Строка над вкладками отчета: что здесь и где сам поиск"""
    return (
        '<div style="font-size:15px;line-height:1.5;color:#4B5563;margin:8px 0">'
        "Здесь отчет проекта: насколько хорошо ищет, как ставили оценки, где ошибается "
        'и почему работает быстро. Сам поиск на вкладке "Поиск" вверху</div>'
    )


# endregion


# region Результаты экспериментов
def load_json(name: str) -> dict | None:
    """results/<name> или None"""
    path = RESULTS_DIR / name
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def frame(
    rows: list[dict] | pd.DataFrame,
    names: dict[str, str] | None = None,
    digits: int = 3,
) -> pd.DataFrame:
    """Строки результатов -> DataFrame с русскими подписями и десятичной запятой.

    Без names берутся все колонки как есть
    """
    df = pd.DataFrame(rows)
    if names:
        df = df[list(names)].rename(columns=names)
    for col in df.select_dtypes("float"):
        df[col] = df[col].map(lambda x: "" if pd.isna(x) else ru(x, f".{digits}f"))
    return df


def error_cases_md(results: dict) -> str:
    """Пять худших запросов v1 -> markdown с цифрами после исправления языков (v2)"""
    out = [
        "Пять запросов с худшим nDCG@10 у итога (Final). v1: текст карточек, "
        "зафиксированный до разметки, v2: в текст добавлены полные названия языков. "
        'В таблицах колонка "метка": консенсус, колонка "судьи": метки каждого из '
        "четырех LLM-судей. Во всех пяти случаях первая стадия (BM25 или RRF) "
        "лучше Final. В четырех случаях ошибку вносит cross-encoder: он обучен на "
        "ms-marco и не считает жесткими ограничения запроса (язык, модальность, "
        "назначение). У q02 к этому добавляются бедный корпус и обрезка языков "
        "в тексте v1\n"
    ]
    interp = step_name("final_interp")
    for case in results["error_analysis"]:
        cause = ERROR_CAUSES.get(case["query_id"])
        out.append(
            f"### {case['query_id']}: {case['query']}\n"
            + (f"Причина: {cause}\n\n" if cause else "")
            + f"Тип: {QUERY_TYPES.get(case['type'], case['type'])}; релевантных "
            f"{case['n_relevant']}, с меткой 2: {case['n_highly_relevant']}\n\n"
            f"nDCG@10 в v1: Final {ru(case['final_ndcg'])}, BM25 {ru(case['bm25_ndcg'])}, "
            f"Dense {ru(case['dense_ndcg'])}, RRF {ru(case['rrf_ndcg'])}\n\n"
            f"В v2: Final {ru(case['v2_final_ndcg'])}, {interp} "
            f"{ru(case['v2_final_interp_ndcg'])}\n"
        )
        out.append("| # | датасет | метка | судьи |\n|---|---|---|---|")
        for i, d in enumerate(case["top5"], 1):
            judges = " ".join(f"{j.split('-')[0]}:{v}" for j, v in d["judges"].items())
            out.append(f"| {i} | {d['doc_id']} | {d['label']} | {judges} |")
        if case["missed"]:
            out.append("\nПропущены документы с меткой 2:")
            out.extend(
                f"- {d['doc_id']}: место в Final {d['final_rank']} (v2 {d['v2_final_rank']}), "
                f"RRF {d['rrf_rank']}, BM25 {d['bm25_rank']}, Dense {d['dense_rank']}"
                for d in case["missed"]
            )
        out.append("")
    return "\n".join(out)


# endregion


# region Мониторинг
STAGE_NAMES = {
    "encode_ms": "кодирование запроса",
    "bm25_ms": "поиск по словам",
    "dense_ms": "поиск по смыслу",
    "fusion_ms": "слияние списков",
    "rerank_ms": "перепроверка",
}


def monitoring() -> tuple[str, pd.DataFrame, pd.DataFrame, Figure | None]:
    """Сводка журнала: число запросов, перцентили времени по шагам, последние запросы"""
    with closing(db()) as conn:
        df = pd.read_sql_query("select * from queries order by ts desc", conn)
    if df.empty:
        return "Запросов пока нет", pd.DataFrame(), pd.DataFrame(), None
    names = {s: step_name(s) for s in STEPS}
    df["step"] = df["system"].map(names).fillna(df["system"])
    stats = (
        df.groupby("step")["total_ms"]
        .agg(
            запусков="count",
            median=lambda s: s.quantile(0.5),
            p95=lambda s: s.quantile(0.95),
        )
        .reset_index()
        .rename(
            columns={
                "step": "шаг",
                "median": "медиана, мс",
                "p95": "95% запусков быстрее, мс",
            }
        )
    )
    summary = (
        f"Запусков: **{len(df)}** (один поиск запускает три шага), "
        f"уникальных запросов: **{df['query'].nunique()}**, пустых выдач: **{(df['n_results'] == 0).sum()}**"
    )
    fig = Figure(figsize=(7, 3))
    ax = fig.subplots()
    final = df[df["system"] == "final"]
    shown = "шаг 3" if not final.empty else "все шаги"
    medians = (final if not final.empty else df)[list(STAGE_NAMES)].median()
    ax.barh(
        list(STAGE_NAMES.values()),
        medians.values,
        color=["#8a5cf6", "#2a6fdb", "#0f9d8a", "#64748b", "#e8590c"],
    )
    ax.set_xlabel(f"медиана времени стадии, мс ({shown})")
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    df["ts"] = pd.to_datetime(df["ts"]).dt.strftime("%d.%m %H:%M:%S")
    recent = (
        df[["ts", "query", "step", "n_results", "total_ms"]]
        .head(20)
        .rename(
            columns={
                "ts": "время",
                "query": "запрос",
                "step": "шаг",
                "n_results": "найдено",
                "total_ms": "мс",
            }
        )
    )
    return summary, frame(stats, digits=1), frame(recent, digits=1), fig


# ширина колонок журнала: время, запрос, шаг, найдено, мс
RECENT_WIDTHS = ["14%", "44%", "26%", "8%", "8%"]


def monitoring_lead(results: dict | None) -> str:
    """Что пишется в журнал и почему время здесь выше эталонной медианы"""
    text = (
        "Каждый поиск в этом демо пишется в журнал SQLite: запрос и время каждого шага. "
        "Здесь время ваших поисков в этой сессии, каждый замер один и без прогрева, "
        "поэтому обычно выше эталонной медианы"
    )
    if results:
        text += (
            f" ({ru(results['latency_v2']['final']['total_ms'], '.0f')} мс у шага 3)"
        )
    return lead_html(text)


# endregion


# region Вкладки с результатами
def system_name(system: str, fallback: str) -> str:
    """Имя системы для таблиц: шаг с главной или русское имя отдельной системы"""
    if system in STEPS:
        return step_name(system)
    return EXTRA_NAMES.get(system, fallback)


def comparison_name(comparison: str) -> str:
    """ "final vs bm25" -> "шаг 3 vs шаг 1"; версии текста v1, v2 остаются как есть"""
    return re.sub(r"[a-z_0-9]+", lambda m: SHORT_NAMES.get(m[0], m[0]), comparison)


def tests_frame(tests: list[dict]) -> pd.DataFrame:
    """Таблица проверок значимости с русскими именами систем"""
    rows = [{**t, "comparison": comparison_name(t["comparison"])} for t in tests]
    return frame(rows, TEST_NAMES)


def show_metrics(results: dict) -> None:
    """Главная таблица, сравнения, исправление языков, абляции -> компоненты вкладки"""
    floor = results["pool_floor"]
    n = results["n_queries"]
    gr.Markdown(f"### Главная таблица ({n} запросов, консенсус четырех LLM-судей)")
    main_rows = [
        {
            **r,
            "name": system_name(r["system"], r["name"]),
            "latency_ms": ru(r["latency_ms"], ".1f"),
        }
        for r in results["main_table"]
    ]
    gr.Dataframe(frame(main_rows, {"name": "система", **METRIC_NAMES}, digits=2))
    main = {r["system"]: r for r in results["main_table"]}
    sig = {(t["metric"], t["comparison"]): t for t in results["significance"]}
    nd, ap = sig["nDCG@10", "final vs bm25"], sig["MAP", "final vs bm25"]
    rrf_ap, step3 = sig["MAP", "rrf vs bm25"], sig["MAP", "final vs rrf"]
    dense_nd = sig["nDCG@10", "dense vs bm25"]
    gr.Markdown(
        "**Итог.** Первая страница: итог "
        f"{ru(main['final']['nDCG@10'], '.2f')} против {ru(main['bm25']['nDCG@10'], '.2f')} "
        f"у поиска по словам, лучше на {nd['wins']} запросах, хуже на {nd['losses']}, "
        f"вровень на {nd['ties']}, p = {ru(nd['Holm p'], '.2f')}. Весь список: MAP "
        f"{ru(main['final']['MAP'], '.2f')} против {ru(main['bm25']['MAP'], '.2f')}, "
        f"p = {ru(ap['Holm p'])}. Шаг 2 дает {ru(rrf_ap['mean diff'], '+.2f')} "
        f"(p = {ru(rrf_ap['Holm p'])}), шаг 3 сверху еще "
        f"{ru(step3['mean diff'], '+.2f')} (p = {ru(step3['Holm p'], '.2f')}, незначимо). "
        f"Только смысл без слов ниже поиска по словам: nDCG@10 "
        f"{ru(main['dense']['nDCG@10'], '.2f')}, p = {ru(dense_nd['Holm p'], '.2f')}, "
        "незначимо. Везде p с поправкой Холма на 10 проверок: меньше 0,05 значит, что "
        "такая разница случайно почти не возникает"
    )
    with gr.Accordion("Подробности", open=False):
        gr.Markdown(
            "- v1: текст карточек, зафиксированный до разметки; v2: в текст добавлены "
            "полные названия языков. Таблица посчитана на v1, демо ищет по v2\n"
            "- MAP и MRR считаются только по оцененным карточкам: неоцененная "
            "выбрасывается из списка, а не считается неподходящей (сжатые списки, "
            "Sakai, 2007)\n"
            '- "MAP, метка 2" засчитывает только полностью подходящие карточки\n'
            f"- время: медиана полного времени запроса по {n} запросам на MacBook с "
            "M-чипом (MPS); медиана, потому что отдельные вызовы энкодера на MPS бывают "
            "выбросами около 0,5 с\n"
            "- на тексте v2, по которому ищет демо, медиана шага 3 "
            f"{ru(results['latency_v2']['final']['total_ms'], '.0f')} мс\n"
            "- у всех систем все 10 первых карточек оценены судьями\n"
            "- случайный порядок уже оцененных карточек "
            f"({ru(floor['share_relevant_in_pool'], '.0%')} из них подходят) дает "
            f"nDCG@10 {ru(floor['random_pool_ndcg@10'])}"
        )
    gr.Plot(plot_main(results))
    gr.Markdown(
        "### Подтверждающие сравнения\n5 пар систем на 2 метрики. Парный "
        "рандомизационный тест (10 000 случайных смен знака), 95% бутстреп-интервал "
        "разницы средних, поправка Холма на все 10 проверок. Лучше, хуже, вровень: "
        "на скольких запросах первая система лучше, хуже, вровень"
    )
    gr.Dataframe(tests_frame(results["significance"]))
    explore = results["exploratory"]
    gr.Markdown(
        "### Разведочные сравнения\nПары появились после разбора ошибок, поэтому "
        "у них свое семейство Холма и выводы предварительные"
    )
    gr.Dataframe(tests_frame(explore["tests"]))
    gr.Markdown(
        "### Исправление языков (v2)\nВ v1 в текст карточки попадали первые 8 кодов "
        "языков в порядке тегов HF, чаще всего алфавитном, и у многоязычных датасетов "
        "терялись Russian и Chinese. В v2 в тексте до 40 полных названий языков "
        "в порядке частоты в корпусе"
    )
    gr.Dataframe(frame(explore["language_fix"]["table"]))
    gr.Markdown("Запросы с языковым ограничением, nDCG@10 в v1 и v2")
    gr.Dataframe(frame(explore["language_fix"]["language_queries"]))
    gr.Markdown(
        "### Чувствительность к правилу консенсуса\n"
        "Итоговая метка: 2, если среднее четырех судей не меньше 1,5; 1, если не "
        "меньше 0,5; иначе 0 (mean_up, основное правило, выбрано до разметки). "
        "mean_down: среднее ровно 0,5 дает метку 0, ровно 1,5 дает метку 1"
    )
    gr.Dataframe(
        frame(
            results["sensitivity"],
            {"rule": "правило", "name": "система", "nDCG@10": "nDCG@10", "MAP": "MAP"},
        )
    )
    gr.Markdown("### Шаг 3 минус шаг 1 по каждому запросу")
    gr.Plot(plot_per_query(results))
    gr.Markdown("### Абляции")
    abl = {r["system"]: r for rows in results["ablations"].values() for r in rows}
    exp = {(t["metric"], t["comparison"]): t for t in explore["tests"]}
    takeaways = {
        "Реранкер": "Перепроверка нейросетью сразу после шага 1: nDCG@10 "
        f"{ru(abl['bm25_ce']['nDCG@10'])}, MAP {ru(abl['bm25_ce']['MAP'])}, у шага 3 "
        f"{ru(abl['final']['nDCG@10'])} и {ru(abl['final']['MAP'])}. Смешивание с "
        f"первой стадией через RRF дает {ru(abl['final_interp']['nDCG@10'])} и "
        f"{ru(abl['final_interp']['MAP'])}, разведочно: p с поправкой Холма "
        f"{ru(exp['nDCG@10', 'final_interp vs final']['Holm p'])} против шага 3",
        "Фьюжн": f"RRF k = 60: nDCG@10 {ru(abl['rrf']['nDCG@10'])}, MAP "
        f"{ru(abl['rrf']['MAP'])}; convex 0,5: {ru(abl['convex']['nDCG@10'])} и "
        f"{ru(abl['convex']['MAP'])}, p с поправкой Холма "
        f"{ru(exp['nDCG@10', 'convex vs rrf']['Holm p'])} в разведочном семействе. "
        "RRF оставили: он работает с рангами и не зависит от шкал BM25 и косинуса, "
        "а alpha для convex пришлось бы подбирать на тех же 30 запросах",
    }
    for title, rows in results["ablations"].items():
        gr.Markdown(f"**{title}**")
        named = [{**r, "name": system_name(r["system"], r["name"])} for r in rows]
        gr.Dataframe(frame(named, {"name": "система", **METRIC_NAMES}, digits=2))
        note = next((v for k, v in takeaways.items() if title.startswith(k)), None)
        if note:
            gr.Markdown(note)
    gr.Plot(plot_depth(results))


def ann_frame(rows: list[dict]) -> pd.DataFrame:
    """Таблица ANN с русскими заголовками колонок"""
    return frame(rows).rename(columns=ANN_NAMES)


def show_ann(ann: dict) -> None:
    """Параметры, память, recall-кривые, сетка PQ и пример провала -> компоненты вкладки"""
    p, mem, cells = ann["params"], ann["memory_bytes"], ann["cells"]
    gr.Markdown(
        "recall@10: какая доля точного топ-10 найдена, относительно полного перебора, "
        "а не по меткам судей. Наборы запросов: 30 тестовых запросов и псевдозапросы "
        "из названий случайных датасетов корпуса"
    )
    gr.Plot(plot_ann(ann))
    with gr.Accordion("Параметры индекса (для специалиста)", open=False):
        gr.Markdown(
            f"- IVF: nlist {p['nlist']} групп, nprobe {p['nprobe']} просматриваемых, в "
            f"группе от {cells['min']} до {cells['max']} векторов\n"
            f"- PQ: m {p['pq_m']}, k {p['pq_k']}; {ru(p['n_docs'], ',')} векторов "
            f"размерности {p['dim']}\n"
            "- память: коды, кодбуки, центроиды и списки "
            f"{ru(mem['index_without_vectors'] / 2**20, '.2f')} МБ против float32 векторов "
            f"{ru(mem['float32_vectors'] / 2**20, '.1f')} МБ, в "
            f"{mem['float32_vectors'] / mem['index_without_vectors']:.0f} раз меньше; "
            f"точная перепроверка {p['shortlist']} кандидатов читает полные векторы\n"
            "- центроиды IVF и кодбуки PQ заморожены в `data/ann/ivfpq_v1.npz` и "
            "`ivfpq_v2.npz`: исходный кэш эмбеддингов не сохранился, а k-means "
            "расходится уже от разницы эмбеддингов порядка 1e-7 между CPU и MPS"
        )
    set_names = {"real": "30 запросов", "pseudo": "псевдозапросы"}
    for name, title in set_names.items():
        gr.Markdown(f"**Точный перебор и IVF-PQ, {title}**")
        gr.Dataframe(ann_frame([ann["sets"][name]["flat"]]))
        gr.Dataframe(ann_frame(ann["sets"][name]["ivf_pq"]))
    gr.Markdown("**Сетка PQ (m, k): сжатие против recall@10, без IVF**")
    gr.Dataframe(ann_frame(ann["pq_grid"]))
    boundary = ann["boundary"]
    worst = boundary["worst"]
    if worst:
        gr.Markdown(
            f"**Провал на границе ячеек.** {boundary['missed_by_cells']} из "
            f"{boundary['total']} документов точного топ-10 (30 запросов по 10) лежат "
            f"в ячейках, которые при nprobe {p['nprobe']} не просматриваются. Худший "
            f'случай: {worst["query_id"]} "{worst["query"]}", документ '
            f"{worst['doc_id']} на месте {worst['exact_rank']} точного поиска, его "
            f"ячейка {worst['cell_rank']}-я по близости центроида к запросу"
        )
    scale = load_json("ann_scale.json")
    if scale:
        sp = scale["params"]
        mem = scale["memory_bytes"]
        gr.Markdown(
            f"### Масштабирование: 15 000, 100 000 и {ru(sp['n_docs'], ',')} карточек\n"
            "Тот же индекс на большом корпусе: чем больше карточек, тем заметнее выигрыш "
            "по времени"
        )
        with gr.Accordion("Как собран большой корпус", open=False):
            gr.Markdown(
                "Отдельный прогон: корпус `corpus_large` в репозитории не хранится, он "
                "собирается из живого каталога HF (`python -m finder.ingest_large`, затем "
                "`python -m finder.ann_scale`), поэтому точные цифры не воспроизводятся. "
                "Меток релевантности для 100K и 500K нет, recall@10 считается относительно "
                "точного поиска. 485 000 добавленных карточек взяты без фильтра качества, "
                "у части из них описание пустое и индексируются только название и теги\n\n"
                f"k-means с nlist {sp['nlist']} учится на выборке {ru(sp['train_size'], ',')} "
                f"векторов. Индекс без векторов {ru(mem['index_without_vectors'] / 2**20, '.1f')} "
                f"МБ против {ru(mem['float32_vectors'] / 2**20, ',.0f')} МБ самих векторов. "
                f"Точный перебор на {ru(sp['n_docs'], ',')} карточках "
                f"{ru(scale['sets']['real']['flat']['ms'], '.2f')} мс против "
                f"{ru(scale['scales'][0]['flat_ms'], '.2f')} мс на 15 000 в том же прогоне"
            )
        if scale.get("scales"):
            scale_rows = [
                {
                    "документов": s["n_docs"],
                    "BM25, мс": s["bm25_ms"],
                    "Dense flat, мс": s["flat_ms"],
                    "IVF@16, мс": s["ivf"]["16"]["ms"],
                    "IVF-PQ@16, мс": s["ivf_pq"]["16"]["ms"],
                    "IVF-PQ@16 recall@10": s["ivf_pq"]["16"]["recall@10"],
                    "float32, МБ": s["float32_bytes"] / 2**20,
                    "индекс, МБ": s["index_total_bytes"] / 2**20,
                }
                for s in scale["scales"]
            ]
            gr.Dataframe(frame(scale_rows))
        gr.Plot(plot_scale(scale))
        if scale.get("ivf_pq_shortlist1000"):
            gr.Markdown(
                "**500K, IVF-PQ, 1000 кандидатов на перепроверку, 30 запросов**"
            )
            gr.Dataframe(ann_frame(scale["ivf_pq_shortlist1000"]))
        scale_names = {
            "real": "30 размеченных запросов",
            "pseudo": "500 псевдозапросов из названий датасетов",
        }
        for name, title in scale_names.items():
            gr.Markdown(
                f"**500K, IVF-PQ, {sp['shortlist']} кандидатов на перепроверку, {title}**"
            )
            gr.Dataframe(ann_frame(scale["sets"][name]["ivf_pq"]))


def show_judges(results: dict) -> None:
    """Согласие судей и устойчивость выводов к выбору судьи -> компоненты вкладки"""
    agr = results["agreement"]
    rows = [
        {
            "судья": j,
            "куратор": v.get("curator", v.get("operator", "")),
            **{f"метка {k}": n for k, n in v["distribution"].items()},
        }
        for j, v in agr["judges"].items()
    ]
    gr.Dataframe(pd.DataFrame(rows))
    gr.Plot(plot_kappa(agr))
    stability = results["judge_stability"]
    gr.Markdown(
        "**Меняется ли вывод, если взять метки одного судьи?** nDCG@10 пяти главных "
        "систем и тау Кендалла с порядком по консенсусу; в последней колонке тау по "
        "всем конфигурациям"
    )
    main, every = stability["main"], stability["all"]
    gr.Dataframe(
        frame(
            [
                {
                    "судья": j,
                    **{
                        system_name(s, SYSTEMS.get(s, s)): v["nDCG@10"][s]
                        for s in main["consensus_order"]
                    },
                    "тау, 5 систем": v["kendall_tau_vs_consensus"],
                    "тау, все конфигурации": every["judges"][j][
                        "kendall_tau_vs_consensus"
                    ],
                }
                for j, v in main["judges"].items()
            ],
            digits=2,
        )
    )
    with gr.Accordion("Раунды разметки и оговорка про прокси", open=False):
        gr.Markdown(
            "Первый раунд: части 1 и 2 пула, второй: часть 3 (60 пар после исправления "
            "языков), третий: часть 4 (2 пары после заморозки индекса IVF-PQ)\n\n"
            "Оговорка: вызовы судей шли через резервный прокси, и по его логам часть "
            "ответов дали предыдущие версии моделей (opus-5, sonnet-5). Согласие и все "
            "выводы посчитаны по тем меткам, что фактически получены. Число вызовов по "
            "частям в `judgments/JUDGE_PROMPT.md`"
        )


# endregion


def load_labels() -> None:
    """Оценки судей по тексту запроса для значков и nDCG@10 в демо"""
    judgments = RESULTS_DIR.parent / "judgments"
    qrels: dict[str, dict[str, int]] = {}
    for line in (judgments / "qrels.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        qrels.setdefault(row["query_id"], {})[row["doc_id"]] = row["relevance"]
    for line in (judgments / "queries.jsonl").read_text(encoding="utf-8").splitlines():
        if line.strip():
            q = json.loads(line)
            labels_by_text[q["text"].lower()] = qrels.get(q["query_id"], {})


def build() -> gr.Blocks:
    """Интерфейс: вкладка поиска и вкладка отчета сразу под шапкой"""
    eng = get_engine()
    doc_langs = get_doc_languages()
    results, ann = load_json("results.json"), load_json("ann.json")
    if results:
        load_labels()
        latency_ms.update({s: v["total_ms"] for s, v in results["latency_v2"].items()})
        main_metrics.update({r["system"]: r for r in results["main_table"]})

    # языки реже 5 карточек в фильтр не берем: на них все равно почти нет запросов
    language_counts = Counter(n for names in doc_langs.values() for n in names)
    languages = sorted((n for n, c in language_counts.items() if c >= 5), key=str.lower)
    tasks = sorted({t for d in eng.docs for t in d["tasks"]})
    licenses = sorted({d["license"] for d in eng.docs if d["license"]})
    modalities = sorted({m for d in eng.docs for m in d["modalities"]})

    with gr.Blocks(title="Dataset Finder") as demo:
        gr.HTML(header_html(len(eng.docs)))
        with gr.Tabs(selected="search", elem_classes="top-tabs") as tabs:
            with gr.Tab("Поиск", id="search"):
                hero = gr.HTML(hero_html(len(eng.docs)))
                with gr.Row(elem_id="search-row"):
                    query = gr.Textbox(
                        label="Запрос",
                        show_label=False,
                        placeholder="Например: Russian named entity recognition",
                        elem_id="query",
                        scale=6,
                    )
                    button = gr.Button(
                        "Найти", elem_id="search-btn", scale=1, min_width=140
                    )
                gr.HTML(
                    chips_label("Запросы, разобранные в презентации:"), padding=False
                )
                with gr.Row(elem_classes="chips"):
                    chips = [
                        gr.Button(
                            q,
                            elem_classes=["chip", "chip-defense"],
                            size="sm",
                            min_width=0,
                        )
                        for q in EXAMPLES[:N_DEFENSE]
                    ]
                gr.HTML(chips_label("Еще примеры:"), padding=False)
                with gr.Row(elem_classes="chips"):
                    chips += [
                        gr.Button(q, elem_classes="chip", size="sm", min_width=0)
                        for q in EXAMPLES[N_DEFENSE:]
                    ]
                gr.HTML(
                    chips_label(
                        f"У этих {len(EXAMPLES)} запросов есть оценки судей и nDCG@10, "
                        "у любых других будет только список"
                    ),
                    padding=False,
                )
                with gr.Accordion("Фильтры по тегам", open=False):
                    with gr.Row():
                        f_lang = gr.Dropdown(languages, multiselect=True, label="Язык")
                        f_task = gr.Dropdown(tasks, multiselect=True, label="Задача")
                        f_lic = gr.Dropdown(
                            licenses, multiselect=True, label="Лицензия"
                        )
                        f_mod = gr.Dropdown(
                            modalities, multiselect=True, label="Модальность"
                        )
                        f_mod_only = gr.Checkbox(
                            label="Только выбранная модальность", value=False
                        )
                    gr.Markdown(
                        "С фильтрами поиск по смыслу перебирает все подходящие "
                        "карточки целиком"
                    )
                filters = [f_lang, f_task, f_lic, f_mod, f_mod_only]

                with gr.Column(visible=False) as result_box:
                    answer = gr.HTML(padding=False)
                    with gr.Accordion(
                        "Показать, как список менялся по шагам",
                        open=False,
                        elem_id="steps-box",
                    ):
                        gr.HTML(steps_note_html(results))
                        with gr.Row(equal_height=False, elem_classes="df-col"):
                            columns = [gr.HTML(padding=False) for _ in COMPARE]
                        if results:
                            gr.HTML(explainers_html(results))
                # после поиска блок сворачивается, чтобы не дублировать колонки шагов
                with gr.Accordion(
                    "Как это работает и насколько хорошо ищет",
                    open=True,
                    visible=bool(results),
                    elem_id="intro-box",
                ) as intro:
                    if results:
                        gr.HTML(
                            how_html(results, load_json("e2e.json"))
                            + numbers_html(results)
                        )
                view_io = (
                    [query, *filters],
                    [answer, *columns, result_box, tabs, hero, intro],
                )
                # имя compare ищет scripts/e2e_latency.py
                button.click(search_view, *view_io, api_name="compare")
                query.submit(search_view, *view_io)
                for btn, q in zip(chips, EXAMPLES, strict=True):
                    btn.click(lambda q=q: q, None, query).then(search_view, *view_io)

            with gr.Tab("Как мы проверяли", id="report"):
                gr.HTML(report_intro_html())
                with gr.Tabs():
                    with gr.Tab("Метрики"):
                        if results:
                            gr.HTML(metrics_lead(results))
                            show_metrics(results)
                        else:
                            gr.Markdown(NO_RESULTS)

                    with gr.Tab("Как ставили оценки"):
                        if results:
                            gr.HTML(judges_lead(results))
                            show_judges(results)
                        else:
                            gr.Markdown(NO_RESULTS)

                    with gr.Tab("Разбор ошибок"):
                        if results:
                            gr.HTML(
                                lead_html(
                                    "Пять запросов, где итог хуже всего. В четырех из "
                                    "пяти ошибку вносит шаг 3: нейросеть не считает язык, "
                                    "модальность и назначение жестким условием"
                                )
                            )
                            gr.Markdown(error_cases_md(results))
                        else:
                            gr.Markdown(NO_RESULTS)

                    with gr.Tab("Быстрый поиск по смыслу (ANN)"):
                        if ann:
                            gr.HTML(ann_lead(ann, load_json("ann_scale.json")))
                            show_ann(ann)
                        else:
                            gr.Markdown(
                                "Нет results/ann.json: запустите `python -m finder.reproduce`"
                            )

                    with gr.Tab("Каждый шаг отдельно"):
                        gr.HTML(
                            lead_html(
                                "Выдача одного шага целиком, включая поиск только по "
                                "смыслу, которого нет среди трех шагов. Запрос берется "
                                'из строки поиска на вкладке "Поиск"'
                            )
                        )
                        system = gr.Radio(
                            [(step_name(s), s) for s in STEPS],
                            value="final",
                            label="Шаг",
                        )
                        single = gr.HTML()
                        gr.Button("Искать этим шагом").click(
                            search_one, [query, system, *filters], single
                        )

                    with gr.Tab("Журнал запросов"):
                        gr.HTML(monitoring_lead(results))
                        summary = gr.Markdown()
                        stats = gr.Dataframe()
                        recent = gr.Dataframe(column_widths=RECENT_WIDTHS)
                        stage_plot = gr.Plot()
                        refresh = gr.Button("Обновить")
                        monitor_out = [summary, stats, recent, stage_plot]
                        refresh.click(monitoring, None, monitor_out)
                        demo.load(monitoring, None, monitor_out)
    return demo


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    # на Hugging Face Spaces сервер слушает 0.0.0.0, локально только 127.0.0.1
    build().launch(
        server_name=os.environ.get("GRADIO_SERVER_NAME", "127.0.0.1"),
        server_port=int(os.environ.get("GRADIO_SERVER_PORT", "7860")),
        theme=THEME,
        css=CSS,
        footer_links=[],
    )
