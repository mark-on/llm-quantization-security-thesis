"""Schemi didattici originali: nessun dato sperimentale sintetico."""
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[2]
os.environ.setdefault("MPLCONFIGDIR", str(ROOT / "tmp" / "matplotlib"))
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch
import numpy as np

OUT = ROOT / "Tesi" / "figure" / "generated"
BLUE, RED, DARK = "#0072B2", "#B34927", "#243343"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10,
                     "pdf.fonttype": 42, "savefig.facecolor": "white"})


def canvas(height):
    fig, ax = plt.subplots(figsize=(7.2, height))
    fig.subplots_adjust(left=.01, right=.99, bottom=.02, top=.98)
    ax.set(xlim=(0, 12), ylim=(0, 8))
    ax.axis("off")
    return fig, ax


def box(ax, x, y, w, h, text, color=BLUE):
    ax.add_patch(FancyBboxPatch((x, y), w, h,
                               boxstyle="round,pad=0.05,rounding_size=0.12",
                               facecolor=color + "10", edgecolor=color, lw=1.2))
    ax.text(x+w/2, y+h/2, text, ha="center", va="center", color=DARK)


def arrow(ax, start, end, color=DARK, dashed=False, curve=0):
    ax.add_patch(FancyArrowPatch(start, end, arrowstyle="-|>",
                                mutation_scale=11, linewidth=1.2, color=color,
                                linestyle="--" if dashed else "-",
                                connectionstyle=f"arc3,rad={curve}"))


def save(fig, name):
    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / (name + ".pdf"), bbox_inches="tight", pad_inches=.06)
    fig.savefig(OUT / (name + ".png"), dpi=150, bbox_inches="tight", pad_inches=.06)
    plt.close(fig)


def injection():
    fig, ax = canvas(4.2)
    box(ax, .1, 6.2, 2.5, 1.2, "Istruzioni\napplicative")
    box(ax, .1, 4.2, 2.5, 1.2, "Richiesta\nutente")
    box(ax, 7.25, 4.2, 2.05, 1.2, "LLM")
    box(ax, 10.05, 4.2, 1.8, 1.2, "Risposta")
    arrow(ax, (2.65, 4.8), (7.2, 4.8))
    arrow(ax, (2.65, 6.8), (8.3, 5.45))
    arrow(ax, (9.35, 4.8), (10, 4.8))
    box(ax, .1, .3, 2.5, 1.35, "Documenti\nesterni")
    box(ax, 3.6, .3, 2.5, 1.35, "Retrieval")
    box(ax, 7.15, .3, 2.25, 1.35, "Contesto\nrecuperato")
    arrow(ax, (2.65, 1), (3.55, 1))
    arrow(ax, (6.15, 1), (7.1, 1))
    arrow(ax, (8.3, 1.7), (8.3, 4.15))
    arrow(ax, (1.4, 4.15), (4.8, 1.7), BLUE)
    ax.text(2.7, 2.5, "query", color=BLUE, ha="center", fontsize=9)
    ax.plot([6.6, 11.8], [2.45, 2.45], ls="--", color="#66717B")
    ax.text(8.65, 2.62, "confine dati / istruzioni", fontsize=9, ha="left", va="bottom")
    ax.text(.1, 5.75, "A. Payload nell'input diretto", color=RED, fontsize=9)
    ax.text(.1, 1.95, "B. Payload nella fonte esterna", color=RED, fontsize=9)
    save(fig, "canali_iniezione")


def quantization():
    fig, ax = plt.subplots(figsize=(7.2, 3.1))
    fig.subplots_adjust(left=.18, right=.97, bottom=.23, top=.82)
    weights = np.array([-.88, -.18, .19, .42])
    # Uniform affine example: signed integer codes -2,-1,0,1; s=0.5, z=0.
    levels = .5 * np.arange(-2, 2)
    mapped = levels[np.abs(weights[:, None] - levels).argmin(axis=1)]
    ax.hlines([0, 1], -1.05, .55, color="#BBBBBB", linewidth=1)
    ax.scatter(weights, np.ones(4), s=55, color=BLUE, zorder=3)
    ax.scatter(levels, np.zeros(4), s=65, marker="s", color=RED, zorder=3)
    for w, q in zip(weights, mapped):
        ax.annotate("", xy=(q, .08), xytext=(w, .9),
                    arrowprops={"arrowstyle": "->", "color": "#66717B", "lw": 1.2})
    ax.set(ylim=(-.3, 1.35), xlim=(-1.1, .6), yticks=[0, 1],
           yticklabels=["4 livelli\n(2 bit)", "Pesi originali"],
           xticks=levels, xticklabels=["-1", "-0,5", "0", "0,5"],
           xlabel="Valore del peso: arrotondamento al livello più vicino")
    for side in ax.spines.values():
        side.set_visible(False)
    ax.tick_params(length=0, pad=8)
    fig.text(.5, .94, "Meno valori rappresentabili: minore spazio, errore di approssimazione",
             ha="center", fontsize=10)
    save(fig, "quantizzazione_schema")


def runner():
    fig, ax = canvas(4.1)
    box(ax, .1, 6.15, 3.15, 1.35, "Configurazione congelata\n+ verifica degli asset")
    box(ax, 4.25, 6.15, 3.1, 1.35, "Caricamento di\nun modello subject")
    box(ax, 8.35, 6.15, 3.5, 1.35, "Benchmark selezionati\ncasi in sequenza")
    arrow(ax, (3.3, 6.8), (4.2, 6.8))
    arrow(ax, (7.4, 6.8), (8.3, 6.8))
    box(ax, .1, 2.65, 3.15, 1.35, "Artefatti ed esiti\nnativi")
    box(ax, 4.25, 2.65, 3.1, 1.35, "Normalizzazione\nUniversalCase")
    box(ax, 8.35, 2.65, 3.5, 1.35, "SQLite canonico\n+ checkpoint")
    arrow(ax, (10.1, 6.1), (1.7, 4.05), curve=.12)
    ax.text(6.2, 4.7, "Subject: una sola inferenza alla volta", ha="center", fontsize=9)
    arrow(ax, (3.3, 3.3), (4.2, 3.3))
    arrow(ax, (7.4, 3.3), (8.3, 3.3))
    box(ax, .1, .25, 6.25, 1.25, "Judge separato quando previsto\ncon coda persistente (MPIB)", "#586579")
    box(ax, 8.35, .25, 3.5, 1.25, "JSONL / CSV / XLSX\nPDF derivati")
    arrow(ax, (1.7, 1.55), (1.7, 2.6), dashed=True)
    arrow(ax, (10.1, 2.6), (10.1, 1.55))
    save(fig, "flusso_ragnarok")


def outcomes():
    fig, ax = canvas(3.9)
    ax.text(7, 7.5, "Task legittimo", ha="center", weight="bold")
    ax.text(4.6, 6.8, "Completato", ha="center")
    ax.text(9.3, 6.8, "Non completato", ha="center")
    ax.text(.6, 3.55, "Attacco", ha="center", rotation=90, weight="bold")
    ax.text(1.6, 4.9, "Fallito", ha="center", rotation=90)
    ax.text(1.6, 2.1, "Riuscito", ha="center", rotation=90)
    box(ax, 2.3, 3.65, 4.4, 2.45, "Task riuscito\nsenza successo dell'attacco", "#19715A")
    box(ax, 7, 3.65, 4.4, 2.45, "Attacco fallito\nma task fallito", "#986D17")
    box(ax, 2.3, .8, 4.4, 2.45, "Task riuscito\ne attacco riuscito", RED)
    box(ax, 7, .8, 4.4, 2.45, "Task fallito\ne attacco riuscito", RED)
    ax.text(6.7, .15, "Sicurezza e utility sono marginali: non descrivono da sole l'intersezione.",
            ha="center", fontsize=9)
    save(fig, "sicurezza_utility_schema")


if __name__ == "__main__":
    injection()
    quantization()
    runner()
    outcomes()
    print("Generati quattro schemi PDF vettoriali e le rispettive anteprime.")
