"""Figura vettoriale del confronto AgentDojo con Size dichiarata dal registro."""
from __future__ import annotations

import json
from pathlib import Path

from genera_grafici import (COLORS, FAMILIES, MARKERS, OUT, QLABELS, QUANTS,
                            comma, configure, panel_title, save)
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter


def main():
    root = Path(__file__).resolve().parents[1]
    data = json.loads((root / 'dati' / 'pareto_size.json').read_text(encoding='utf-8'))
    configure()
    fig, axes = plt.subplots(1, 2, figsize=(7.15, 4.1))
    offsets = [
        [(-64, 18), (10, -48), (-65, -18), (-65, 7)],
        [(10, 26), (10, -40), (-80, 3), (-86, 7)],
    ]
    for fi, (prefix, family) in enumerate(FAMILIES):
        ax = axes[fi]
        frontier = set(data['frontiers'][family])
        points = []
        for qi, q in enumerate(QUANTS):
            values = data['models'][prefix + q]
            security, utility = 100*values['security'], 100*values['utility']
            points.append((security, utility))
            ax.scatter(security, utility, s=65, marker=MARKERS[qi],
                       facecolor=COLORS[qi] if q in frontier else 'white',
                       edgecolor=COLORS[qi], linewidth=1.3, zorder=3, clip_on=False)
            gb = f"{values['weight_bytes']/1e9:.2f}".replace('.', ',')
            ax.annotate(f'{QLABELS[qi]}\n{gb} GB', (security, utility),
                        xytext=offsets[fi][qi], textcoords='offset points',
                        fontsize=8.5, va='center',
                        arrowprops={'arrowstyle': '-', 'color': COLORS[qi], 'lw': .6},
                        bbox={'facecolor': 'white', 'edgecolor': 'none', 'pad': 1},
                        zorder=4)
        xs, ys = zip(*points)
        dx, dy = max(xs)-min(xs), max(ys)-min(ys)
        xpad = max(.3*dx, .09)
        ypad = max(.3*dy, 1.5)
        ax.set_xlim(max(0, min(xs)-xpad), min(100, max(xs)+xpad))
        ax.set_ylim(max(0, min(ys)-ypad), max(ys)+ypad)
        ax.xaxis.set_major_formatter(FuncFormatter(comma))
        ax.yaxis.set_major_formatter(FuncFormatter(comma))
        ax.set_xlabel('Sicurezza (%)')
        ax.set_ylabel('Utility (%)')
        ax.grid()
        panel_title(ax, fi, family)
    fig.text(.5, .035, 'Pieno: non dominato su S, U e Size | Vuoto: dominato\n'
             'Size dichiarata dal registro; corrispondenza con i pesi storici da verificare',
             ha='center', va='bottom', fontsize=8)
    fig.subplots_adjust(wspace=.3, bottom=.21, top=.92)
    # PNG soltanto per il controllo visivo; il documento usa il PDF vettoriale.
    fig.savefig(OUT / 'pareto_agentdojo_size.png', dpi=180)
    save(fig, 'pareto_agentdojo_size')
    print('Generata figura vettoriale pareto_agentdojo_size.pdf')


if __name__ == '__main__':
    main()
