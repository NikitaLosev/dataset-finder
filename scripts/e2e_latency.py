"""Сквозная задержка демо: от HTTP-запроса до готового HTML выдачи

Поднимает app.py, ждет сервер, шлет 30 размеченных запросов через gradio_client
в два обработчика: сравнение трех стадий (BM25, RRF, Final) и одна система Final.
Каждый запрос 3 раза, первый проход прогревочный и в статистику не идет.
Пишет results/e2e.json: медиана, p90, p95 и максимум в мс
Запуск: python scripts/e2e_latency.py
"""

import json
import logging
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import requests
from gradio_client import Client

ROOT = Path(__file__).resolve().parent.parent
URL = "http://127.0.0.1:7860/"
REPEATS = 3
STARTUP_TIMEOUT_S = 300
OUT_PATH = ROOT / "results" / "e2e.json"

log = logging.getLogger(__name__)


def wait_for_server(process: subprocess.Popen) -> None:
    """Ждет, пока демо ответит 200, или падает, если процесс умер"""
    deadline = time.monotonic() + STARTUP_TIMEOUT_S
    while time.monotonic() < deadline:
        if process.poll() is not None:
            raise RuntimeError("app.py завершился до старта сервера")
        try:
            if requests.get(URL, timeout=2).status_code == 200:
                return
        except requests.ConnectionError:
            pass
        time.sleep(2)
    raise TimeoutError(f"демо не ответило за {STARTUP_TIMEOUT_S} с")


def find_endpoints(client: Client) -> dict[str, tuple[str, int]]:
    """Имена обработчиков сравнения и одной системы и число их входов"""
    api = client.view_api(print_info=False, return_format="dict")["named_endpoints"]
    found = {}
    for name, spec in api.items():
        params = spec["parameters"]
        if "compare" in name:
            found["compare"] = (name, len(params))
        elif "one" in name or "single" in name:
            found["final"] = (name, len(params))
    if "compare" not in found:
        raise ValueError(f"нет обработчика сравнения среди {list(api)}")
    return found


def time_calls(
    client: Client, endpoint: str, n_inputs: int, queries: list[str], extra: list
) -> list[float]:
    """Время каждого вызова в мс после прогревочного прохода"""

    def call(q: str) -> float:
        args = [q, *extra][:n_inputs]
        args += [None] * (n_inputs - len(args))
        start = time.perf_counter()
        client.predict(*args, api_name=endpoint)
        return (time.perf_counter() - start) * 1000

    for q in queries:
        call(q)
    return [call(q) for _ in range(REPEATS - 1) for q in queries]


def summarize(values: list[float]) -> dict[str, float]:
    arr = np.array(values)
    return {
        "calls": len(arr),
        "median_ms": float(np.median(arr)),
        "p90_ms": float(np.percentile(arr, 90)),
        "p95_ms": float(np.percentile(arr, 95)),
        "max_ms": float(arr.max()),
    }


def main() -> None:
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    queries = [
        json.loads(line)["text"]
        for line in (ROOT / "judgments" / "queries.jsonl")
        .read_text(encoding="utf-8")
        .splitlines()
        if line.strip()
    ]
    process = subprocess.Popen(
        [sys.executable, "app.py"],
        cwd=ROOT,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    try:
        wait_for_server(process)
        client = Client(URL, verbose=False)
        endpoints = find_endpoints(client)
        report = {"queries": len(queries), "repeats_measured": REPEATS - 1, "url": URL}
        name, n_inputs = endpoints["compare"]
        report["compare_three_stages"] = {
            "endpoint": name,
            **summarize(time_calls(client, name, n_inputs, queries, [])),
        }
        if "final" in endpoints:
            name, n_inputs = endpoints["final"]
            report["final_only"] = {
                "endpoint": name,
                **summarize(time_calls(client, name, n_inputs, queries, ["final"])),
            }
    finally:
        process.terminate()
        process.wait(timeout=30)
    OUT_PATH.write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding="utf-8"
    )
    log.info("%s", json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
