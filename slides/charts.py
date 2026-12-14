"""Графики для слайдов в палитре презентации: python slides/charts.py

Встроенные диаграммы pptxgenjs Keynote не рисует, поэтому графики идут картинками
"""

import json
from pathlib import Path

import matplotlib
import matplotlib.ticker

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = Path(__file__).resolve().parent / "charts"
INK = "#0B0F19"
GRAY = "#6B7280"
ORANGE = "#FF9D00"
YELLOW = "#FFD21E"
RED = "#E5484D"
DPI = 220


def comma(value: float, digits: int) -> str:
    """Десятичная запятая, как на слайдах и в демо"""
    return f"{value:.{digits}f}".replace(".", ",")


COMMA_AXIS = matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:g}".replace(".", ","))

MAIN = [
    ("bm25", "BM25"),
    ("dense", "Dense"),
    ("bm25_ce", "BM25 + CE"),
    ("rrf", "RRF"),
    ("final", "Final"),
]
DEPTHS = [("final@10", 10), ("final@20", 20), ("final", 50), ("final@100", 100)]
JUDGES = [
    ("fable-5.2", "Fable 5.2\n(Лосев)"),
    ("opus-5.5", "Opus 5.5\n(Фадеев)"),
    ("sonnet-5.5", "Sonnet 5.5\n(Глухов)"),
    ("haiku-5.5", "Haiku 5.5\n(Данилов)"),
]


def style_axes(ax: plt.Axes) -> None:
    """Убирает лишние рамки, как на графиках Hub"""
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=INK, labelsize=11, length=0)
    ax.yaxis.grid(color="#E5E7EB", lw=0.8)
    ax.set_axisbelow(True)


def rows_by_system(results: dict) -> dict[str, dict]:
    """Строки главной таблицы и абляций по имени системы"""
    rows = {r["system"]: r for r in results["main_table"]}
    for group in results["ablations"].values():
        for r in group:
            rows.setdefault(r["system"], r)
    return rows


def save_main(rows: dict[str, dict]) -> None:
    """nDCG@10 и MAP пяти главных систем"""
    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    x = np.arange(len(MAIN))
    for shift, metric, color in [(-0.2, "nDCG@10", GRAY), (0.2, "MAP", ORANGE)]:
        values = [rows[s][metric] for s, _ in MAIN]
        bars = ax.bar(x + shift, values, 0.38, color=color, label=metric)
        ax.bar_label(
            bars,
            labels=[comma(v, 3) for v in values],
            fontsize=10,
            color=INK,
            padding=3,
        )
    ax.set_xticks(x, [name for _, name in MAIN])
    ax.set_ylim(0.6, 1.0)
    ax.legend(frameon=False, loc="upper left", ncol=2, fontsize=11)
    style_axes(ax)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "main.png", dpi=DPI)
    plt.close(fig)


def save_depth(rows: dict[str, dict]) -> None:
    """Качество и задержка при разной глубине реранка"""
    fig, ax = plt.subplots(figsize=(7.0, 5.0))
    labels = [f"топ-{k}\n{rows[s]['latency_ms']:.0f} мс" for s, k in DEPTHS]
    x = np.arange(len(DEPTHS))
    for metric, color in [("nDCG@10", RED), ("MAP", ORANGE)]:
        values = [rows[s][metric] for s, _ in DEPTHS]
        ax.plot(x, values, marker="o", lw=3, ms=8, color=color, label=metric)
        for xi, v in zip(x, values, strict=True):
            ax.annotate(
                comma(v, 3),
                (xi, v),
                textcoords="offset points",
                xytext=(0, 9),
                ha="center",
                fontsize=10,
                color=INK,
            )
    ax.axvspan(0.6, 1.4, color=YELLOW, alpha=0.35, lw=0)
    ax.text(1, 0.945, "топ-20: кандидат", ha="center", va="top", fontsize=12, color=INK)
    ax.set_xticks(x, labels)
    ax.set_ylim(0.78, 0.95)
    ax.yaxis.set_major_formatter(COMMA_AXIS)
    ax.legend(frameon=False, loc="lower left", ncol=2, fontsize=11)
    style_axes(ax)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "depth.png", dpi=DPI)
    plt.close(fig)


def save_judges(agreement: dict) -> None:
    """Распределение меток 0, 1, 2 у каждого судьи"""
    fig, ax = plt.subplots(figsize=(4.6, 4.3))
    names = [
        name.split("\n")[0].replace(" 5.5", "").replace(" 5.2", "")
        for _, name in JUDGES
    ]
    left = np.zeros(len(JUDGES))
    for grade, color in [("0", RED), ("1", GRAY), ("2", ORANGE)]:
        values = np.array(
            [agreement["judges"][j]["distribution"][grade] for j, _ in JUDGES]
        )
        bars = ax.barh(
            names, values, left=left, color=color, label=f"метка {grade}", height=0.7
        )
        ax.bar_label(
            bars, label_type="center", color="white", fontsize=14, fontweight="bold"
        )
        left += values
    ax.invert_yaxis()
    ax.set_xticks([])
    ax.spines[["top", "right", "bottom", "left"]].set_visible(False)
    ax.tick_params(colors=INK, labelsize=15, length=0)
    ax.legend(
        frameon=False,
        loc="lower center",
        ncol=3,
        fontsize=13,
        bbox_to_anchor=(0.45, 1.0),
        handlelength=1.0,
        columnspacing=0.8,
    )
    fig.tight_layout()
    fig.savefig(OUT_DIR / "judges.png", dpi=DPI)
    plt.close(fig)


def save_ann(ann: dict) -> None:
    """recall@10 и время IVF и IVF-PQ при разном nprobe на 30 размеченных запросах"""
    real = ann["sets"]["real"]
    fig, ax = plt.subplots(figsize=(7.4, 5.0))
    for key, name, color in [
        ("ivf", "IVF, точные векторы", GRAY),
        ("ivf_pq", "IVF-PQ + реранк 200", ORANGE),
    ]:
        ms = [r["ms"] for r in real[key]]
        rec = [r["recall@10"] for r in real[key]]
        ax.plot(ms, rec, marker="o", lw=3, ms=8, color=color, label=name)
        if key == "ivf":
            first = real[key][0]
            ax.annotate(
                f"nprobe {first['nprobe']}",
                (first["ms"], first["recall@10"]),
                textcoords="offset points",
                xytext=(8, -4),
                ha="left",
                fontsize=12,
                color=GRAY,
            )
        if key == "ivf_pq":
            for r in real[key]:
                if r["nprobe"] == 16:
                    # Подпись снизу со стрелкой: слева от точки лежит серая nprobe 8
                    ax.annotate(
                        "nprobe 16",
                        (r["ms"], r["recall@10"]),
                        textcoords="offset points",
                        xytext=(12, -34),
                        ha="left",
                        fontsize=12,
                        color=INK,
                        arrowprops={"arrowstyle": "-", "color": INK, "lw": 1},
                    )
                elif r["nprobe"] in (1, 4, 64):
                    ax.annotate(
                        f"nprobe {r['nprobe']}",
                        (r["ms"], r["recall@10"]),
                        textcoords="offset points",
                        xytext=(10, -4 if r["nprobe"] == 1 else -16),
                        ha="left",
                        fontsize=12,
                        color=INK,
                    )
    flat = real["flat"]
    ax.axvline(flat["ms"], color=RED, lw=2, ls="--")
    ax.annotate(
        f"точный перебор\n{comma(flat['ms'], 2)} мс",
        (flat["ms"], 0.62),
        textcoords="offset points",
        xytext=(8, 0),
        fontsize=12,
        color=RED,
    )
    ax.set_xscale("log")
    ticks = [0.1, 0.2, 0.5, 1, 2, 4]
    ax.set_xticks(ticks, [f"{t:g}".replace(".", ",") for t in ticks])
    ax.yaxis.set_major_formatter(
        matplotlib.ticker.FuncFormatter(lambda v, _: comma(v, 2))
    )
    ax.xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
    ax.set_xlabel("время на запрос, мс (лог. шкала)", fontsize=13, color=INK)
    ax.set_ylabel("recall@10 к точному поиску", fontsize=13, color=INK)
    ax.legend(
        frameon=False, loc="center right", bbox_to_anchor=(1.0, 0.45), fontsize=12
    )
    style_axes(ax)
    ax.tick_params(labelsize=12)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "ann.png", dpi=DPI)
    plt.close(fig)


def save_kappa(agreement: dict) -> None:
    """Попарная квадратично взвешенная каппа судей"""
    names = [j for j, _ in JUDGES]
    short = ["Fable", "Opus", "Sonnet", "Haiku"]
    mat = np.eye(len(names))
    for p in agreement["pairwise"]:
        a, b = p["pair"].split(" vs ")
        i, j = names.index(a), names.index(b)
        mat[i, j] = mat[j, i] = p["weighted kappa"]
    fig, ax = plt.subplots(figsize=(3.3, 3.3))
    cmap = matplotlib.colormaps["YlOrBr"]
    ax.imshow(mat, cmap=cmap, vmin=0.6, vmax=1.3)
    # Пара Fable и Opus: в части 1 обоих в основном обслуживала opus-5, каппа завышена
    inflated = {(0, 1), (1, 0)}
    for i in range(len(names)):
        for j in range(len(names)):
            ax.text(
                j,
                i,
                comma(mat[i, j], 2) + ("*" if (i, j) in inflated else ""),
                ha="center",
                va="center",
                fontsize=14,
                color=INK,
                fontweight="bold" if i != j else "normal",
            )
    ax.set_xticks(range(len(names)), short)
    ax.set_yticks(range(len(names)), short)
    ax.tick_params(labelsize=13, colors=INK, length=0)
    for side in ax.spines.values():
        side.set_visible(False)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "kappa.png", dpi=DPI)
    plt.close(fig)


def save_scale(scale: dict) -> None:
    """Время точного поиска и IVF-PQ при росте базы, один прогон масштаба"""
    entries = scale["scales"]
    names = [f"{e['n_docs'] // 1000}K" for e in entries]
    flat = [e["flat_ms"] for e in entries]
    ivfpq = [e["ivf_pq"]["16"]["ms"] for e in entries]
    fig, ax = plt.subplots(figsize=(7.0, 4.6))
    x = np.arange(len(entries))
    for shift, values, color, label in [
        (-0.2, flat, GRAY, "точный перебор"),
        (0.2, ivfpq, ORANGE, "IVF-PQ, nprobe 16"),
    ]:
        bars = ax.bar(x + shift, values, 0.38, color=color, label=label)
        ax.bar_label(
            bars,
            labels=[comma(v, 2) for v in values],
            fontsize=12,
            color=INK,
            padding=3,
        )
    ax.set_xticks(x, [f"{n} карточек" for n in names])
    ax.set_ylabel("время на запрос, мс", fontsize=13, color=INK)
    ax.set_ylim(0, max(flat) * 1.18)
    ax.yaxis.set_major_formatter(COMMA_AXIS)
    ax.legend(frameon=False, loc="upper left", fontsize=12)
    style_axes(ax)
    ax.tick_params(labelsize=13)
    fig.tight_layout()
    fig.savefig(OUT_DIR / "scale.png", dpi=DPI)
    plt.close(fig)


def main() -> None:
    results = json.loads(
        (ROOT / "results" / "results.json").read_text(encoding="utf-8")
    )
    OUT_DIR.mkdir(exist_ok=True)
    rows = rows_by_system(results)
    save_main(rows)
    save_depth(rows)
    save_judges(results["agreement"])
    save_kappa(results["agreement"])
    save_ann(json.loads((ROOT / "results" / "ann.json").read_text(encoding="utf-8")))
    save_scale(
        json.loads((ROOT / "results" / "ann_scale.json").read_text(encoding="utf-8"))
    )


if __name__ == "__main__":
    main()
