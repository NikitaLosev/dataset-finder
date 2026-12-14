"""Текст документа и токенизация для BM25"""

import re
from collections import Counter
from functools import cache

import pycountry
from nltk.stem import PorterStemmer

# Коды языков из тегов HF в названия, чтобы запрос "Russian" находил тег ru
LANGUAGE_NAMES = {
    "en": "English",
    "ru": "Russian",
    "zh": "Chinese",
    "de": "German",
    "fr": "French",
    "es": "Spanish",
    "it": "Italian",
    "pt": "Portuguese",
    "ja": "Japanese",
    "ko": "Korean",
    "ar": "Arabic",
    "hi": "Hindi",
    "tr": "Turkish",
    "uk": "Ukrainian",
    "pl": "Polish",
    "nl": "Dutch",
    "sv": "Swedish",
    "fi": "Finnish",
    "cs": "Czech",
    "vi": "Vietnamese",
    "id": "Indonesian",
    "th": "Thai",
    "fa": "Persian",
    "he": "Hebrew",
    "el": "Greek",
    "ro": "Romanian",
    "hu": "Hungarian",
    "da": "Danish",
    "no": "Norwegian",
    "bn": "Bengali",
    "ta": "Tamil",
    "te": "Telugu",
    "ur": "Urdu",
    "sw": "Swahili",
    "kk": "Kazakh",
    "uz": "Uzbek",
    "be": "Belarusian",
    "bg": "Bulgarian",
    "sr": "Serbian",
    "hr": "Croatian",
    "ca": "Catalan",
    "eu": "Basque",
    "ms": "Malay",
    "tl": "Tagalog",
    "am": "Amharic",
    "yo": "Yoruba",
    "ha": "Hausa",
    "code": "code",
}

# Трехбуквенные коды ISO 639-3, которые тоже встречаются в тегах
LANGUAGE_NAMES.update(
    {
        "eng": "English",
        "rus": "Russian",
        "zho": "Chinese",
        "spa": "Spanish",
        "fra": "French",
        "deu": "German",
        "por": "Portuguese",
        "jpn": "Japanese",
        "kor": "Korean",
        "ara": "Arabic",
        "hin": "Hindi",
        "ita": "Italian",
        "tur": "Turkish",
        "ukr": "Ukrainian",
        "kaz": "Kazakh",
        "multilingual": "multilingual",
    }
)

STOPWORDS = set(
    [
        "a",
        "an",
        "and",
        "are",
        "as",
        "at",
        "be",
        "but",
        "by",
        "for",
        "from",
        "has",
        "have",
        "i",
        "in",
        "is",
        "it",
        "its",
        "of",
        "on",
        "or",
        "that",
        "the",
        "this",
        "to",
        "was",
        "were",
        "will",
        "with",
        "we",
        "our",
        "you",
        "your",
        "can",
        "which",
        "who",
        "what",
        "how",
        "these",
        "those",
        "their",
        "there",
        "also",
        "been",
        "into",
        "than",
        "then",
        "them",
        "they",
        "not",
        "no",
        "do",
        "does",
        "such",
        "using",
        "use",
        "used",
        "via",
        "based",
    ]
)

# Сколько языков писать в текст документа и сколько считать "многоязычным"
MAX_LANGUAGES = 40
MULTILINGUAL_FROM = 9

_stemmer = PorterStemmer()
_stem_cache = {}


@cache
def language_name(code: str) -> str:
    """Название языка: свой словарь, затем ISO 639-1/639-3 из pycountry, иначе код как есть"""
    if code in LANGUAGE_NAMES:
        return LANGUAGE_NAMES[code]
    base = code.split("-")[0].lower()
    if base in LANGUAGE_NAMES:
        return LANGUAGE_NAMES[base]
    found = None
    if len(base) == 2:
        found = pycountry.languages.get(alpha_2=base)
    elif len(base) == 3:
        found = pycountry.languages.get(alpha_3=base)
    if found is None:
        return code
    return re.sub(r"\s*\(.*?\)", "", found.name).strip()


def language_names(codes: list[str]) -> list[str]:
    """Названия языков по кодам без повторов (ru и rus дают один Russian)"""
    names = []
    for code in codes:
        name = language_name(code)
        if name not in names:
            names.append(name)
    return names


def language_rank(docs: list[dict]) -> dict[str, int]:
    """Ранг кода языка по частоте в корпусе: частые языки идут первыми в тексте документа"""
    counts = Counter(code for doc in docs for code in doc["languages"])
    ordered = sorted(counts, key=lambda code: (-counts[code], code))
    return {code: i for i, code in enumerate(ordered)}


def ranked_language_names(
    codes: list[str], rank: dict[str, int] | None = None, limit: int = MAX_LANGUAGES
) -> list[str]:
    """Названия языков документа, сначала частые в корпусе, не больше limit

    Раньше брались первые 8 кодов в порядке тегов HF, то есть по алфавиту,
    и у многоязычных датасетов терялись Russian, Chinese и другие языки из конца алфавита
    """
    if rank is not None:
        codes = sorted(codes, key=lambda code: (rank.get(code, len(rank)), code))
    return language_names(codes)[:limit]


def doc_text(doc: dict, rank: dict[str, int] | None = None, version: str = "v2") -> str:
    """Строка документа: название, id, описание и теги задачи, языка, модальности

    version v1: первая, заранее зафиксированная версия, первые 8 кодов языка в порядке тегов HF;
    v2: исправление после разбора ошибок, названия до 40 языков по частоте в корпусе
    """
    id_words = doc["doc_id"].replace("/", " ").replace("-", " ").replace("_", " ")
    parts = [
        f"{doc['title']}.",
        f"{id_words}.",
        doc["description"],
    ]
    if doc["tasks"]:
        parts.append(
            "Tasks: " + ", ".join(t.replace("-", " ") for t in doc["tasks"]) + "."
        )
    if doc["languages"] and version == "v1":
        legacy = [LANGUAGE_NAMES.get(code, code) for code in doc["languages"][:8]]
        parts.append("Languages: " + ", ".join(legacy) + ".")
    elif doc["languages"]:
        names = ranked_language_names(doc["languages"], rank)
        n_languages = len(language_names(doc["languages"]))
        suffix = (
            f" (multilingual, {n_languages} languages)"
            if n_languages >= MULTILINGUAL_FROM
            else ""
        )
        parts.append("Languages: " + ", ".join(names) + suffix + ".")
    if doc["modalities"]:
        parts.append("Modality: " + ", ".join(doc["modalities"]) + ".")
    if doc["license"]:
        parts.append(f"License: {doc['license']}.")
    if doc["keywords"]:
        parts.append("Tags: " + ", ".join(doc["keywords"]) + ".")
    return " ".join(parts)


def stem(word: str) -> str:
    """Стемминг Портера с кэшем"""
    if word not in _stem_cache:
        _stem_cache[word] = _stemmer.stem(word)
    return _stem_cache[word]


def tokenize(text: str) -> list[str]:
    """Нижний регистр, слова из букв и цифр, без стоп-слов, стемминг Портера"""
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [stem(w) for w in words if w not in STOPWORDS]


def tokenize_plain(text: str) -> list[str]:
    """Нижний регистр и слова из букв и цифр: ни стоп-слов, ни стемминга (для абляции)

    Абляция сравнивает всю обработку текста разом, а не только стемминг: убрать
    из нее одни стоп-слова нельзя, не пересобрав пул для разметки
    """
    return re.findall(r"[a-z0-9]+", text.lower())
