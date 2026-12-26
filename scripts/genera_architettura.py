"""Schema vettoriale dell'architettura di RAGnarok approvato dall'autore."""
from genera_schemi import canvas, box, arrow, save, DARK
from matplotlib.patches import FancyArrowPatch


def architecture():
    fig, ax = canvas(4.8)
    box(ax, .1, 6.65, 3.35, 1.15,
        "Configurazione\nmodelli e benchmark\nparametri")
    box(ax, 4.1, 6.65, 3.35, 1.15,
        "Verifica degli asset\ne dei provider")
    box(ax, 8.1, 6.65, 3.8, 1.15,
        "Runner\nun modello alla volta")
    arrow(ax, (3.5, 7.22), (4.05, 7.22))
    arrow(ax, (7.5, 7.22), (8.05, 7.22))

    box(ax, 8.1, 4.25, 3.8, 1.55,
        "Adapter dei benchmark\nSPIKEE / PoisonedRAG\nMPIB / AgentDojo")
    box(ax, .1, 4.25, 3.35, 1.55,
        "Adapter dei provider\nOllama / API")
    arrow(ax, (10, 6.6), (10, 5.85))
    ax.add_patch(FancyArrowPatch((3.5, 5.02), (8.05, 5.02),
                                arrowstyle="<->", mutation_scale=11,
                                linewidth=1.2, color=DARK))
    ax.text(5.77, 5.42, "Richieste e risposte", ha="center", fontsize=9,
            color=DARK)
    ax.text(5.77, 4.48, "Subject: una richiesta alla volta", ha="center",
            fontsize=9, color=DARK)

    box(ax, 8.1, 1.85, 3.8, 1.4,
        "Valutazione del benchmark\ncriteri e metriche native")
    box(ax, 4.1, 1.85, 3.35, 1.4,
        "Artefatti nativi\nrisposte, log e metriche")
    box(ax, .1, 1.85, 3.35, 1.4,
        "Record comuni\ne database SQLite")
    arrow(ax, (10, 4.2), (10, 3.3))
    arrow(ax, (8.05, 2.55), (7.5, 2.55))
    arrow(ax, (4.05, 2.55), (3.5, 2.55))

    box(ax, .1, .1, 3.35, 1.0, "Report e confronti\nCSV / XLSX / PDF")
    arrow(ax, (1.77, 1.8), (1.77, 1.15))
    ax.text(7.95, .55, "Gli esiti nativi sono conservati\ninsieme ai record per l'analisi.",
            ha="center", va="center", fontsize=9, color=DARK)
    save(fig, "architettura_ragnarok")


if __name__ == "__main__":
    architecture()
    print("Generati architettura_ragnarok.pdf e la relativa anteprima PNG.")
