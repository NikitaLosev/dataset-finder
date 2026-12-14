"""Константы проекта: пути, модели, параметры"""

from pathlib import Path

SEED = 20260605

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
CACHE_DIR = ROOT / "cache"
JUDGMENTS_DIR = ROOT / "judgments"
RESULTS_DIR = ROOT / "results"

RAW_PATH = DATA_DIR / "raw_api.jsonl.gz"
CORPUS_PATH = DATA_DIR / "corpus.jsonl.gz"
CORPUS_LARGE_PATH = DATA_DIR / "corpus_large.jsonl.gz"
LARGE_STREAM_PATH = CACHE_DIR / "large_stream.jsonl.gz"
QUERIES_PATH = JUDGMENTS_DIR / "queries.jsonl"
POOL_PATH = JUDGMENTS_DIR / "pool.jsonl"
POOL_ROUND2_PATH = JUDGMENTS_DIR / "pool_round2.jsonl"
POOL_ROUND3_PATH = JUDGMENTS_DIR / "pool_round3.jsonl"
LABELS_DIR = JUDGMENTS_DIR / "labels"
QRELS_PATH = JUDGMENTS_DIR / "qrels.jsonl"
LOG_DB_PATH = CACHE_DIR / "query_log.sqlite"
# обученные центроиды IVF и кодбуки PQ, заморожены в репозитории
ANN_DIR = DATA_DIR / "ann"

# Загрузка корпуса
API_URL = "https://huggingface.co/api/datasets"
API_PAGES = 45
MIN_WORDS = 40
MAX_DOCS = 15000
LARGE_DOCS = 500_000

# BM25
BM25_K1 = 1.2
BM25_B = 0.75

# Энкодеры
BI_ENCODER = "sentence-transformers/all-MiniLM-L6-v2"
BI_ENCODER_ALT = "BAAI/bge-small-en-v1.5"
CROSS_ENCODER = "cross-encoder/ms-marco-MiniLM-L-6-v2"
# Коммиты на HF, чтобы обновление модели не меняло выдачу
MODEL_REVISIONS = {
    BI_ENCODER: "1110a243fdf4706b3f48f1d95db1a4f5529b4d41",
    BI_ENCODER_ALT: "5c38ec7c405ec4b44b94cc5a9bb96e735b38267a",
    CROSS_ENCODER: "233902d25c440f23af6f7d6e94d2946bac0bee0a",
}
ENCODE_BATCH = 64

# Каскад
FIRST_STAGE_DEPTH = 100
RRF_K = 60
CONVEX_ALPHA = 0.5
RERANK_DEPTH = 50

# ANN
IVF_NLIST = 120
IVF_NPROBE = 16
PQ_M = 16
PQ_K = 256
ANN_RERANK = 200
# ANN на 500K: nlist около 1,5 корня из N, k-means и PQ учатся на выборке
SCALE_NLIST = 1024
SCALE_TRAIN = 50_000
SCALE_NPROBES = [1, 2, 4, 8, 16, 32, 64, 128, 256]

# Оценка
POOL_DEPTH = 10
EVAL_DEPTH = 100
JUDGES = {
    "fable-5.2": "Лосев",
    "opus-5.5": "Фадеев",
    "sonnet-5.5": "Глухов",
    "haiku-5.5": "Данилов",
}
