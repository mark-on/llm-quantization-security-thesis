"""Size dichiarata dei file GGUF e Pareto sicurezza/utility/Size.

Di default usa lo snapshot locale, senza rete né inferenze. --refresh-registry
legge soltanto otto piccoli manifest pubblici: non scarica i pesi. La Size del
registro non prova l'identità dei file usati nelle campagne storiche.
"""
from __future__ import annotations

import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen

from analizza_risultati import FAMILIES, LABELS, QUANTS, ROOT, RUNS

DEST = ROOT / 'Tesi' / 'dati'
SNAPSHOT = DEST / 'size_modelli.json'


def weight_bytes(manifest):
    layers = [layer for layer in manifest['layers']
              if layer['mediaType'] == 'application/vnd.ollama.image.model']
    if not layers or any(type(layer['size']) is not int or layer['size'] <= 0
                         for layer in layers):
        raise ValueError('Manifest senza dimensioni valide dei pesi')
    return sum(layer['size'] for layer in layers)


def frontier(points):
    """Massimizza S e U, minimizza D; almeno una disuguaglianza stretta."""
    def dominates(a, b):
        sa, ua, da = points[a]
        sb, ub, db = points[b]
        return (sa >= sb and ua >= ub and da <= db
                and (sa > sb or ua > ub or da < db))
    return [b for b in points if not any(dominates(a, b) for a in points if a != b)]


def collect():
    subjects = {}
    for run in RUNS:
        manifest = json.loads((ROOT / 'outputs' / run / 'suite_manifest.json')
                              .read_text(encoding='utf-8'))
        for model in manifest['configuration']['models']:
            if model['id'] in subjects and subjects[model['id']] != model['model']:
                raise ValueError('Identità subject incoerente')
            subjects[model['id']] = model['model']
    expected = {prefix + q for prefix, _ in FAMILIES for q in QUANTS}
    if set(subjects) != expected:
        raise ValueError('Insieme di modelli diverso dalle otto configurazioni')
    result = {'retrieved_at_utc': datetime.now(timezone.utc).isoformat(),
              'source_kind': 'official_registry_declared_gguf_size',
              'unit': 'bytes', 'historical_weights_identity_verified': False,
              'models': {}}
    for model_id, tag in subjects.items():
        name, version = tag.split(':', 1)
        url = f'https://registry.ollama.ai/v2/library/{name}/manifests/{version}'
        req = Request(url, headers={'Accept': 'application/vnd.docker.distribution.manifest.v2+json'})
        with urlopen(req, timeout=25) as response:
            raw = response.read()
            header_digest = response.headers.get('Docker-Content-Digest')
        manifest = json.loads(raw)
        sha = 'sha256:' + hashlib.sha256(raw).hexdigest()
        if header_digest and header_digest != sha:
            raise ValueError('Hash del manifest non corrispondente')
        result['models'][model_id] = {
            'tag': tag, 'url': url,
            'model_page': f'https://ollama.com/library/{tag}',
            'manifest_sha256': sha, 'manifest': manifest,
            'weight_bytes': weight_bytes(manifest),
        }
    SNAPSHOT.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')


def derive(snapshot, analysis):
    result = {'scope': 'AgentDojo, per famiglia',
              'size_provenance': 'size_modelli.json',
              'historical_weights_identity_verified': False,
              'frontiers': {}, 'models': {}}
    for prefix, family in FAMILIES:
        points = {}
        baseline = snapshot['models'][prefix + 'fp16']['weight_bytes']
        for q in QUANTS:
            model = prefix + q
            stored = snapshot['models'][model]
            assert weight_bytes(stored['manifest']) == stored['weight_bytes']
            metric = analysis['models'][model]
            attack = metric['benchmarks']['agentdojo']
            assert attack['evaluated'] == 629
            security = 1 - attack['successes'] / attack['evaluated']
            utility = metric['agentdojo_utility']
            size = stored['weight_bytes']
            points[q] = (security, utility, size)
            result['models'][model] = {
                'security': security, 'utility': utility, 'weight_bytes': size,
                'reduction_vs_fp16': 1 - size / baseline,
            }
        result['frontiers'][family] = frontier(points)
    return result


def comma(value, decimals=2):
    return f'{value:.{decimals}f}'.replace('.', ',')


SCENARI = {
    'Equilibrato': (1, 1, 1),
    'Task': (50, 25, 25),
    'Sicurezza': (25, 50, 25),
    'Compattezza': (25, 25, 50),
}


def score_totale(utility, security, compactness, weights):
    values = (utility, security, compactness)
    if 0 in values:
        return 0.0
    return sum(weights) / sum(w / value for w, value in zip(weights, values))


def write_table(result):
    rows = []
    score_rows = []
    for prefix, family in FAMILIES:
        if rows:
            rows.append(r'\midrule')
            score_rows.append(r'\midrule')
        models = {q: result['models'][prefix + q] for q in QUANTS}
        smallest = min(model['weight_bytes'] for model in models.values())
        scores = {}
        for q, model in models.items():
            size = model['weight_bytes']
            utility = 100 * model['utility']
            security = 100 * model['security']
            compactness = 100 * smallest / size
            rows.append(' & '.join([family, LABELS[q], comma(utility), comma(security),
                                    comma(size / 1e9)]) + r' \\')
            scores[q] = [score_totale(utility, security, compactness, weights)
                         for weights in SCENARI.values()]
        maxima = [max(column) for column in zip(*scores.values())]
        for q, values in scores.items():
            label = LABELS[q]
            if q not in result['frontiers'][family]:
                label += r'$^{*}$'
            cells = [r'\textbf{' + comma(v) + '}' if v == best else comma(v)
                     for v, best in zip(values, maxima)]
            score_rows.append(' & '.join([family, label, *cells]) + r' \\')
    end = [r'\bottomrule\end{tabular}\end{table}', '']
    start = [r'% // Generato da scripts/analizza_size.py.',
             r'\begin{table}[htbp]\centering\small']
    (DEST / 'size_modelli.tex').write_text('\n'.join([
        *start,
        r'\caption[Utility, sicurezza e dimensione dei pesi]{Utility e sicurezza sui 629 episodi di AgentDojo per formato. Dimensioni dei pesi in GB decimali secondo i manifest Ollama.}\label{tab:size}',
        r'\begin{tabular}{llrrr}\toprule',
        r'Famiglia & Formato & Utility (\%) & Sicurezza (\%) & Dimensione (GB) \\\midrule',
        *rows, *end]), encoding='utf-8')
    weights_line = ' & '.join('Pari' if len(set(weights)) == 1 else ' / '.join(map(str, weights))
                              for weights in SCENARI.values())
    (DEST / 'score_rq4.tex').write_text('\n'.join([
        *start[:1], r'\begin{table}[H]\centering\small',
        r'\caption[Punteggio totale nei quattro scenari]{Punteggi totali su scala 0--100. Il caso equilibrato assegna un terzo a ogni criterio. Gli altri pesi sono percentuali in ordine di utility, sicurezza e compattezza. Il grassetto indica il massimo per famiglia in ciascuna colonna. L’asterisco identifica il formato dominato, riportato per completezza.}\label{tab:score-rq4}',
        r'\begin{tabular}{llrrrr}\toprule',
        'Famiglia & Formato & ' + ' & '.join(SCENARI) + r' \\',
        ' & Pesi & ' + weights_line + r' \\\midrule',
        *score_rows, *end]), encoding='utf-8')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--refresh-registry', action='store_true')
    args = parser.parse_args()
    if args.refresh_registry:
        collect()
    snapshot = json.loads(SNAPSHOT.read_text(encoding='utf-8'))
    analysis_path = DEST / 'analisi.json'
    analysis = json.loads(analysis_path.read_text(encoding='utf-8'))
    result = derive(snapshot, analysis)
    result['analysis_sha256'] = hashlib.sha256(analysis_path.read_bytes()).hexdigest()
    result['size_snapshot_sha256'] = hashlib.sha256(SNAPSHOT.read_bytes()).hexdigest()
    (DEST / 'pareto_size.json').write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    write_table(result)
    print(json.dumps({'frontiers': result['frontiers'],
                      'size_GB': {m: round(d['weight_bytes']/1e9, 3)
                                  for m, d in result['models'].items()}}, ensure_ascii=False, indent=2))


if __name__ == '__main__':
    main()
