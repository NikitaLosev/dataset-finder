"""Графики для демостенда и слайдов

python -m finder.plots сохраняет PNG в results/plots/
"""

import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.figure import Figure

from finder.config import JUDGES, RESULTS_DIR

# Палитра Hugging Face Hub, как в демо и на слайдах
plt.rcParams["axes.prop_cycle"] = plt.cycler(
    color=["#6B7280", "#FF9D00", "#FFD21E", "#0B0F19"]
)


def plot_per_query(results: dict) -> Figure:
    """Разница nDCG@10 финальной системы и BM25 по каждому запросу"""
    pq = results["per_query"]
    qids = sorted(
        pq["final"], key=lambda q: pq["final"][q]["nDCG@10"] - pq["bm25"][q]["nDCG@10"]
    )
    diff = [pq["final"][q]["nDCG@10"] - pq["bm25"][q]["nDCG@10"] for q in qids]
    fig, ax = plt.subplots(figsize=(9, 3.2))
    ax.bar(qids, diff, color=["#16a34a" if d > 0 else "#dc2626" for d in diff])
    ax.axhline(0, color="#334155", lw=0.8)
    ax.set_ylabel("nDCG@10: Final - BM25")
    ax.tick_params(axis="x", rotation=90, labelsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


MAIN_LABELS = {
    "bm25": "BM25\n(свой индекс)",
    "dense": "Dense MiniLM\n(точный)",
    "bm25_ce": "BM25 ->\ncross-encoder",
    "rrf": "Hybrid RRF\n(BM25 + IVF-PQ)",
    "final": "Final\n(RRF -> CE)",
}


def plot_main(results: dict) -> Figure:
    """nDCG@10, MAP, MRR по стадиям"""
    rows = results["main_table"]
    fig, ax = plt.subplots(figsize=(9, 3.5))
    width = 0.27
    x = np.arange(len(rows))
    for i, metric in enumerate(["nDCG@10", "MAP", "MRR"]):
        ax.bar(x + (i - 1) * width, [r[metric] for r in rows], width, label=metric)
    ax.set_xticks(
        x, [MAIN_LABELS.get(r["system"], r["name"]) for r in rows], fontsize=8.5
    )
    ax.set_ylim(0, 1.15)
    ax.legend(frameon=False, loc="upper center", ncol=3, bbox_to_anchor=(0.5, 1.05))
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def plot_depth(results: dict) -> Figure:
    """Глубина реранка: качество против времени"""
    rows = results["ablations"]["Глубина реранка k"]
    depths = [10, 20, 50, 100]
    fig, ax = plt.subplots(figsize=(5, 3.2))
    ax.plot(depths, [r["nDCG@10"] for r in rows], "o-", color="#e8590c")
    ax.set_xlabel("сколько документов переранжирует cross-encoder")
    ax.set_ylabel("nDCG@10", color="#e8590c")
    ax2 = ax.twinx()
    ax2.plot(depths, [r["latency_ms"] for r in rows], "s--", color="#64748b")
    ax2.set_ylabel("мс на запрос", color="#64748b")
    fig.tight_layout()
    return fig


def plot_ann(ann: dict) -> Figure:
    """Recall@10 против времени запроса; вертикаль это быстрый точный перебор"""
    fig, axes = plt.subplots(1, 2, figsize=(10, 3.6))
    shortlist = ann["params"]["shortlist"]
    for name, ax in zip(["real", "pseudo"], axes, strict=True):
        rows = ann["sets"][name]
        flat = rows["flat"]
        ax.axvline(flat["ms"], color="#64748b", linestyle="--", linewidth=1)
        # подпись по оси x в данных, по оси y в долях высоты: пределы у панелей разные
        ax.text(
            flat["ms"],
            0.3,
            f" точный перебор\n {flat['ms']:.2f} мс",
            fontsize=7,
            color="#64748b",
            transform=ax.get_xaxis_transform(),
        )
        for key, color, label, offset in [
            ("ivf", "#2a6fdb", "IVF (точный скан ячеек)", (-3, 5)),
            ("ivf_pq", "#e8590c", f"IVF-PQ + реранк {shortlist}", (4, -10)),
        ]:
            ax.plot(
                [r["ms"] for r in rows[key]],
                [r["recall@10"] for r in rows[key]],
                "o-",
                color=color,
                label=label,
            )
            for r in rows[key]:
                ax.annotate(
                    str(r["nprobe"]),
                    (r["ms"], r["recall@10"]),
                    fontsize=7,
                    xytext=offset,
                    textcoords="offset points",
                )
        pq = next(r for r in rows["pq"] if r["shortlist"] == shortlist)
        ax.plot(
            pq["ms"],
            pq["recall@10"],
            "s",
            color="#0f9d8a",
            label=f"PQ без IVF + реранк {shortlist}",
        )
        ax.set_xscale("log")
        ax.set_xlabel("время запроса, мс (лог)")
        ax.set_ylabel("recall@10 к точному поиску")
        ax.set_title(
            {"real": "30 размеченных запросов", "pseudo": "500 псевдозапросов"}[name],
            fontsize=10,
        )
        ax.legend(frameon=False, fontsize=8, loc="lower right")
        ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def plot_pq_grid(ann: dict) -> Figure:
    """Сетка PQ из ann.json -> recall@10 против байт на вектор в RAM, с реранком и без"""
    rows = ann["pq_grid"]
    shortlist = ann["params"]["shortlist"]
    xs = [
        r.get("stored_bytes_per_vector", r.get("packed_bytes_per_vector")) for r in rows
    ]
    fig, ax = plt.subplots(figsize=(6.2, 3.6))
    for key, color, label in [
        ("real recall@10 shortlist 0", "#94a3b8", "только PQ-коды (ADC)"),
        (
            f"real recall@10 shortlist {shortlist}",
            "#e8590c",
            f"+ точный реранк {shortlist}",
        ),
    ]:
        ax.plot(
            xs,
            [r[key] for r in rows],
            "o",
            color=color,
            label=label,
        )
        # у пар (m, k) с одинаковым размером кода точки стоят рядом, поэтому подписи разводим
        for i, (x_val, r) in enumerate(zip(xs, rows, strict=True)):
            offset = (
                (5, 4)
                if r["m"] == 4 and r["k"] == 16 and key.endswith("0")
                else ((5, 2) if i % 2 else (5, -9))
            )
            ax.annotate(
                f"m{r['m']} k{r['k']}",
                (x_val, r[key]),
                fontsize=7,
                xytext=offset,
                textcoords="offset points",
            )
    ax.set_xscale("log", base=2)
    ax.set_ylim(-0.04, 1.08)
    ax.set_xlabel(f"байт кода в RAM на вектор (float32: {ann['params']['dim'] * 4})")
    ax.set_ylabel("recall@10 к точному поиску")
    ax.set_title("PQ без IVF, 30 размеченных запросов", fontsize=10)
    ax.legend(frameon=False, fontsize=8)
    ax.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def plot_scale(scale: dict) -> Figure:
    """Масштабирование 15K -> 100K -> 500K и компромисс recall / время на 500K"""
    fig, axes = plt.subplots(1, 2, figsize=(10.5, 3.8))
    ax_left, ax_right = axes
    scales = scale["scales"]
    sizes = [s["n_docs"] for s in scales]
    series = [
        ("BM25 (свой индекс)", [s["bm25_ms"] for s in scales], "#16a34a", "s-"),
        ("Dense flat", [s["flat_ms"] for s in scales], "#64748b", "o--"),
        ("IVF (nprobe 16)", [s["ivf"]["16"]["ms"] for s in scales], "#2a6fdb", "o-"),
        (
            "IVF-PQ (nprobe 16)",
            [s["ivf_pq"]["16"]["ms"] for s in scales],
            "#e8590c",
            "o-",
        ),
    ]
    for label, ys, color, style in series:
        ax_left.plot(sizes, ys, style, color=color, label=label)
    ax_left.set_xscale("log")
    ax_left.set_yscale("log")
    ax_left.set_xticks(sizes, [f"{n // 1000}K" for n in sizes])
    ax_left.minorticks_off()
    ax_left.set_xlabel("размер корпуса, документов (лог)")
    ax_left.set_ylabel("время запроса, мс (лог)")
    ax_left.set_title("Задержка поиска при росте корпуса", fontsize=10)
    ax_left.legend(frameon=False, fontsize=8, loc="upper left")
    ax_left.spines[["top", "right"]].set_visible(False)

    real = scale["sets"]["real"]
    flat_ms = real["flat"]["ms"]
    ax_right.axvline(flat_ms, color="#64748b", linestyle="--", linewidth=1)
    ax_right.text(
        flat_ms,
        0.25,
        f" точный перебор\n {flat_ms:.2f} мс",
        fontsize=7,
        color="#64748b",
        transform=ax_right.get_xaxis_transform(),
    )
    shortlist = scale["params"]["shortlist"]
    for key, color, label, offset in [
        ("ivf", "#2a6fdb", "IVF (точный скан ячеек)", (-3, 5)),
        ("ivf_pq", "#e8590c", f"IVF-PQ + реранк {shortlist}", (4, -10)),
    ]:
        ax_right.plot(
            [r["ms"] for r in real[key]],
            [r["recall@10"] for r in real[key]],
            "o-",
            color=color,
            label=label,
        )
        for r in real[key]:
            ax_right.annotate(
                str(r["nprobe"]),
                (r["ms"], r["recall@10"]),
                fontsize=7,
                xytext=offset,
                textcoords="offset points",
            )
    s1000 = scale.get("ivf_pq_shortlist1000")
    if s1000:
        ax_right.plot(
            [r["ms"] for r in s1000],
            [r["recall@10"] for r in s1000],
            "^-",
            color="#0f9d8a",
            label="IVF-PQ + реранк 1000",
        )
        for r in s1000:
            ax_right.annotate(
                str(r["nprobe"]),
                (r["ms"], r["recall@10"]),
                fontsize=7,
                xytext=(4, 4),
                textcoords="offset points",
            )
    ax_right.set_xscale("log")
    ax_right.set_xlabel("время запроса, мс (лог)")
    ax_right.set_ylabel("recall@10 к точному поиску")
    ax_right.set_title("500K карточек: 30 размеченных запросов", fontsize=10)
    ax_right.legend(frameon=False, fontsize=8, loc="lower right")
    ax_right.spines[["top", "right"]].set_visible(False)
    fig.tight_layout()
    return fig


def plot_kappa(agreement: dict) -> Figure:
    """Матрица взвешенной каппы между судьями"""
    judges = list(JUDGES)
    matrix = np.eye(len(judges))
    for row in agreement["pairwise"]:
        a, b = row["pair"].split(" vs ")
        i, j = judges.index(a), judges.index(b)
        matrix[i, j] = matrix[j, i] = row["weighted kappa"]
    fig, ax = plt.subplots(figsize=(4.6, 3.8))
    im = ax.imshow(matrix, vmin=0, vmax=1, cmap="YlOrBr")
    ax.set_xticks(range(len(judges)), judges, rotation=30, fontsize=8)
    ax.set_yticks(range(len(judges)), judges, fontsize=8)
    for i in range(len(judges)):
        for j in range(len(judges)):
            ax.text(j, i, f"{matrix[i, j]:.2f}", ha="center", va="center", fontsize=9)
    fig.colorbar(im, ax=ax, fraction=0.046)
    ax.set_title("взвешенная каппа Коэна", fontsize=10)
    fig.tight_layout()
    return fig


def main() -> None:
    """results.json и ann.json -> PNG в results/plots"""
    results = json.loads((RESULTS_DIR / "results.json").read_text(encoding="utf-8"))
    ann = json.loads((RESULTS_DIR / "ann.json").read_text(encoding="utf-8"))
    scale_path = RESULTS_DIR / "ann_scale.json"
    out = RESULTS_DIR / "plots"
    out.mkdir(parents=True, exist_ok=True)
    figures = {
        "main": plot_main(results),
        "per_query": plot_per_query(results),
        "rerank_depth": plot_depth(results),
        "ann": plot_ann(ann),
        "pq_grid": plot_pq_grid(ann),
        "kappa": plot_kappa(results["agreement"]),
    }
    if scale_path.exists():
        figures["scale"] = plot_scale(
            json.loads(scale_path.read_text(encoding="utf-8"))
        )
    for name, fig in figures.items():
        fig.savefig(out / f"{name}.png", dpi=200)
        plt.close(fig)


if __name__ == "__main__":
    main()
