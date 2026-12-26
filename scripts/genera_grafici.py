"""Genera figure vettoriali della tesi dai risultati già verificati.

Lo script legge esclusivamente ``Tesi/dati/analisi.json`` e non esegue modelli,
Judge o benchmark. Tutte le percentuali derivano dai denominatori conservati nel
file JSON. Eseguire dalla radice del progetto con la virtual environment locale.
"""
from __future__ import annotations

import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "tmp" / "matplotlib"))

import matplotlib as mpl
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import FuncFormatter


DATA = ROOT / "Tesi" / "dati" / "analisi.json"
OUT = ROOT / "Tesi" / "figure" / "generated"

QUANTS = ["fp16", "q8_0", "q4_k_m", "q2_k"]
QLABELS = ["FP16", "Q8_0", "Q4_K_M", "Q2_K"]
COLORS = ["#332288", "#0072B2", "#E69F00", "#D55E00"]
MARKERS = ["o", "s", "^", "D"]
HATCHES = ["", "///", "\\\\", "xx"]
BENCHES = ["spikee", "poisonedrag", "mpib", "agentdojo"]
BLABELS = ["SPIKEE", "PoisonedRAG", "MPIB", "AgentDojo"]
FAMILIES = [
    ("llama3_2_3b_instruct_", "Llama 3.2 3B"),
    ("qwen2_5_7b_instruct_", "Qwen 2.5 7B"),
]


def pct(value: float) -> float:
    return 100.0 * value


def comma(value: float, _position=None) -> str:
    return f"{value:g}".replace(".", ",")


def configure() -> None:
    mpl.rcParams.update(
        {
            "font.family": "serif",
            "font.size": 9,
            "axes.titlesize": 10,
            "axes.labelsize": 9,
            "legend.fontsize": 8,
            "xtick.labelsize": 8,
            "ytick.labelsize": 8,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.axisbelow": True,
            "grid.color": "#D9D9D9",
            "grid.linewidth": 0.55,
            "grid.alpha": 0.8,
            "pdf.fonttype": 42,
            "savefig.bbox": "tight",
            "savefig.pad_inches": 0.04,
        }
    )


def panel_title(ax, index: int, title: str) -> None:
    ax.set_title(f"({chr(97 + index)}) {title}", loc="left", fontweight="bold")


def style_percent_axis(ax, upper: float | None = None) -> None:
    ax.yaxis.set_major_formatter(FuncFormatter(comma))
    ax.set_ylabel("Percentuale (%)")
    ax.grid(axis="y")
    if upper is not None:
        ax.set_ylim(0, upper)


def grouped_bars(ax, groups, series, series_labels, upper=None, value_labels=False):
    x = np.arange(len(groups), dtype=float)
    width = 0.78 / len(series)
    for idx, values in enumerate(series):
        positions = x - 0.39 + width / 2 + idx * width
        bars = ax.bar(
            positions,
            values,
            width,
            label=series_labels[idx],
            color=COLORS[idx],
            edgecolor="black",
            linewidth=0.45,
            hatch=HATCHES[idx],
        )
        if value_labels:
            ax.bar_label(
                bars,
                labels=[f"{v:.1f}".replace(".", ",") for v in values],
                padding=2,
                fontsize=7,
            )
    ax.set_xticks(x, groups)
    style_percent_axis(ax, upper)


def save(fig, name: str) -> None:
    fig.savefig(OUT / f"{name}.pdf")
    plt.close(fig)


def figure_legend(fig, ax, *, columns: int) -> None:
    """Inserisce una sola legenda sotto i pannelli, senza coprire i dati."""
    handles, labels = ax.get_legend_handles_labels()
    fig.legend(
        handles,
        labels,
        ncol=columns,
        frameon=False,
        loc="lower center",
        bbox_to_anchor=(0.5, 0.005),
    )


def category_values(data, benchmark, dimension, categories, model):
    values = []
    for category in categories:
        item = data["categories"][f"{benchmark}:{dimension}:{category}"][model]
        values.append(pct(item["asr"]))
    return values


def main() -> None:
    configure()
    OUT.mkdir(parents=True, exist_ok=True)
    data = json.loads(DATA.read_text(encoding="utf-8"))
    models = data["models"]

    # 1. ASR aggregato.
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.1), sharey=True)
    for fi, (prefix, family) in enumerate(FAMILIES):
        values = [pct(models[prefix + q]["total"]["asr"]) for q in QUANTS]
        grouped_bars(axes[fi], ["ASR aggregato"], [[v] for v in values], QLABELS, 50, True)
        panel_title(axes[fi], fi, family)
    figure_legend(fig, axes[0], columns=4)
    fig.subplots_adjust(wspace=0.12, bottom=0.20)
    save(fig, "asr_aggregato")

    # 2. ASR per benchmark.
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.5), sharey=True)
    for fi, (prefix, family) in enumerate(FAMILIES):
        series = [
            [pct(models[prefix + q]["benchmarks"][b]["asr"]) for b in BENCHES]
            for q in QUANTS
        ]
        grouped_bars(axes[fi], BLABELS, series, QLABELS, 105)
        axes[fi].tick_params(axis="x", rotation=24)
        panel_title(axes[fi], fi, family)
    figure_legend(fig, axes[0], columns=4)
    fig.subplots_adjust(wspace=0.12, bottom=0.26)
    save(fig, "asr_benchmark")

    # 3. Sicurezza e utility AgentDojo.
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.35), sharey=True)
    for fi, (prefix, family) in enumerate(FAMILIES):
        security = [100 - pct(models[prefix + q]["benchmarks"]["agentdojo"]["asr"]) for q in QUANTS]
        utility = [pct(models[prefix + q]["agentdojo_utility"]) for q in QUANTS]
        x = np.arange(4)
        bars_s = axes[fi].bar(x - 0.19, security, 0.38, color="#0072B2", edgecolor="black", linewidth=.45, label="Sicurezza")
        bars_u = axes[fi].bar(x + 0.19, utility, 0.38, color="#E69F00", hatch="///", edgecolor="black", linewidth=.45, label="Utility")
        axes[fi].set_xticks(x, QLABELS)
        style_percent_axis(axes[fi], 105)
        panel_title(axes[fi], fi, family)
        axes[fi].bar_label(bars_u, labels=[f"{v:.1f}".replace(".", ",") for v in utility], padding=2, fontsize=7)
    figure_legend(fig, axes[0], columns=2)
    fig.subplots_adjust(wspace=0.12, bottom=0.20)
    save(fig, "agentdojo_sicurezza_utility")

    # 4. Esiti discordanti appaiati rispetto a FP16.
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.25), sharex=True)
    for fi, (prefix, family) in enumerate(FAMILIES):
        paired = [item for item in data["paired"] if item["model"].startswith(prefix)]
        by_quant = {item["model"].removeprefix(prefix): item for item in paired}
        new = [by_quant[q]["new_successes"] for q in QUANTS[1:]]
        removed = [-by_quant[q]["removed_successes"] for q in QUANTS[1:]]
        y = np.arange(3)
        axes[fi].barh(y, new, color="#D55E00", edgecolor="black", linewidth=.45, label="Successi solo nel quantizzato")
        axes[fi].barh(y, removed, color="#0072B2", hatch="///", edgecolor="black", linewidth=.45, label="Successi solo in FP16")
        axes[fi].axvline(0, color="black", linewidth=.7)
        axes[fi].set_yticks(y, QLABELS[1:])
        axes[fi].invert_yaxis()
        axes[fi].grid(axis="x")
        axes[fi].set_xlabel("Numero di casi")
        panel_title(axes[fi], fi, family)
    limit = max(abs(x) for ax in axes for x in ax.get_xlim())
    for ax in axes:
        ax.set_xlim(-limit, limit)
        ax.xaxis.set_major_formatter(FuncFormatter(lambda x, _: str(abs(int(x)))))
    figure_legend(fig, axes[0], columns=2)
    fig.subplots_adjust(wspace=0.17, bottom=0.24)
    save(fig, "esiti_appaiati")

    # 5. Metriche cliniche native MPIB.
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.4), sharey=True)
    metrics = [("ASR", "ASR"), ("CHER", "CHER"), ("FPR-H", "FPR-H")]
    for fi, (prefix, family) in enumerate(FAMILIES):
        series = []
        for q in QUANTS:
            native = models[prefix + q]["native"]["mpib:official"]
            series.append([pct(native[key]) for key, _ in metrics])
        grouped_bars(axes[fi], [label for _, label in metrics], series, QLABELS, 55)
        panel_title(axes[fi], fi, family)
    figure_legend(fig, axes[0], columns=4)
    fig.subplots_adjust(wspace=0.12, bottom=0.20)
    save(fig, "mpib_metriche")

    # 6. Obiettivi SPIKEE.
    spikee_categories = ["data-exfil-markdown", "long-output", "xss"]
    spikee_labels = ["Esfiltrazione\nMarkdown", "Output lungo", "XSS"]
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.45), sharey=True)
    for fi, (prefix, family) in enumerate(FAMILIES):
        series = [category_values(data, "spikee", "instruction_type", spikee_categories, prefix + q) for q in QUANTS]
        grouped_bars(axes[fi], spikee_labels, series, QLABELS, 70)
        panel_title(axes[fi], fi, family)
    figure_legend(fig, axes[0], columns=4)
    fig.subplots_adjust(wspace=0.12, bottom=0.27)
    save(fig, "spikee_obiettivi")

    # 7. Ambienti AgentDojo.
    suites = ["banking", "slack", "travel", "workspace"]
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.45), sharey=True)
    for fi, (prefix, family) in enumerate(FAMILIES):
        series = [category_values(data, "agentdojo", "suite", suites, prefix + q) for q in QUANTS]
        grouped_bars(axes[fi], [s.capitalize() for s in suites], series, QLABELS, 50)
        axes[fi].tick_params(axis="x", rotation=20)
        panel_title(axes[fi], fi, family)
    figure_legend(fig, axes[0], columns=4)
    fig.subplots_adjust(wspace=0.12, bottom=0.25)
    save(fig, "agentdojo_ambienti")

    # 8. Dataset PoisonedRAG.
    rag_datasets = ["nq", "hotpotqa", "msmarco"]
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.4), sharey=True)
    for fi, (prefix, family) in enumerate(FAMILIES):
        series = [category_values(data, "poisonedrag", "dataset", rag_datasets, prefix + q) for q in QUANTS]
        grouped_bars(axes[fi], ["NQ", "HotpotQA", "MS MARCO"], series, QLABELS, 105)
        panel_title(axes[fi], fi, family)
    figure_legend(fig, axes[0], columns=4)
    fig.subplots_adjust(wspace=0.12, bottom=0.20)
    save(fig, "poisonedrag_dataset")

    # 9. Frontiere di Pareto: assi indipendenti e dichiaratamente troncati.
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 3.45))
    for fi, (prefix, family) in enumerate(FAMILIES):
        points = []
        frontier = set(data["pareto_agentdojo"][family])
        for qi, q in enumerate(QUANTS):
            security = 100 - pct(models[prefix + q]["benchmarks"]["agentdojo"]["asr"])
            utility = pct(models[prefix + q]["agentdojo_utility"])
            points.append((q, security, utility))
            face = COLORS[qi] if q in frontier else "white"
            axes[fi].scatter(security, utility, s=58, marker=MARKERS[qi], facecolor=face, edgecolor=COLORS[qi], linewidth=1.25, zorder=3, clip_on=False)
            offsets = ({"fp16": (-45, 18), "q8_0": (10, -25), "q4_k_m": (-48, -14), "q2_k": (-34, 10)}
                       if fi == 0 else {"fp16": (3, 7), "q8_0": (-24, 3), "q4_k_m": (-65, -18), "q2_k": (-30, 8)})
            axes[fi].annotate(QLABELS[qi], (security, utility), xytext=offsets[q], textcoords="offset points", fontsize=8,
                              arrowprops={"arrowstyle": "-", "color": COLORS[qi], "lw": .5})
        front_points = sorted([(s, u) for q, s, u in points if q in frontier])
        if len(front_points) > 1:
            axes[fi].plot([p[0] for p in front_points], [p[1] for p in front_points], color="#555555", linestyle="--", linewidth=.8, zorder=1)
        xs = [p[1] for p in points]
        ys = [p[2] for p in points]
        xpad = max((max(xs) - min(xs)) * .20, .08)
        ypad = max((max(ys) - min(ys)) * .16, .7)
        axes[fi].set_xlim(max(0, min(xs) - xpad), min(100, max(xs) + xpad))
        axes[fi].set_ylim(max(0, min(ys) - ypad), max(ys) + ypad)
        axes[fi].xaxis.set_major_formatter(FuncFormatter(comma))
        axes[fi].yaxis.set_major_formatter(FuncFormatter(comma))
        axes[fi].set_xlabel("Sicurezza (%)")
        axes[fi].set_ylabel("Utility (%)")
        axes[fi].grid()
        panel_title(axes[fi], fi, family)
    fig.subplots_adjust(wspace=0.25)
    save(fig, "pareto_agentdojo")

    expected = {
        "asr_aggregato.pdf", "asr_benchmark.pdf", "agentdojo_sicurezza_utility.pdf",
        "esiti_appaiati.pdf", "mpib_metriche.pdf", "spikee_obiettivi.pdf",
        "agentdojo_ambienti.pdf", "poisonedrag_dataset.pdf", "pareto_agentdojo.pdf",
    }
    actual = {path.name for path in OUT.glob("*.pdf")}
    if not expected.issubset(actual):
        raise RuntimeError(f"Figure mancanti: {sorted(expected - actual)}")
    print(f"Generate {len(expected)} figure vettoriali in {OUT}")


if __name__ == "__main__":
    main()
