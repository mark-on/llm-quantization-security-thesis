"""Controlli offline su sorgenti, figure, fonti e database della tesi."""
import collections
import hashlib
import json
import re
import sqlite3
from pathlib import Path

from analizza_risultati import RUNS, ROOT as PROJECT
from audita_fonti import entries

ROOT = PROJECT / 'Tesi'


def active_sources():
    seen = set()

    def visit(path):
        if path in seen:
            return
        seen.add(path)
        text = path.read_text(encoding='utf-8')
        # Ignore commented template inclusions and notes.
        text = re.sub(r'(?m)(?<!\\)%.*$', '', text)
        yield path, text
        for name in re.findall(r'\\(?:input|include)\{([^}]+)\}', text):
            child = ROOT / name
            if not child.suffix:
                child = child.with_suffix('.tex')
            yield from visit(child)

    return list(visit(ROOT / 'main.tex'))


def check_sources():
    sources = active_sources()
    for path, source in sources:
        # Controllo statico: non sostituisce la compilazione LaTeX.
        source = re.sub(r'\\begin\{verbatim\}[\s\S]*?\\end\{verbatim\}', '', source)
        depth = 0
        for brace in re.findall(r'(?<!\\)[{}]', source):
            depth += 1 if brace == '{' else -1
            assert depth >= 0, f'Graffa chiusa senza apertura: {path}'
        assert depth == 0, f'Graffe sbilanciate: {path}'
        environments = []
        for operation, name in re.findall(r'\\(begin|end)\{([^}]+)\}', source):
            if operation == 'begin':
                environments.append(name)
            else:
                assert environments and environments.pop() == name, f'Ambiente sbilanciato: {path}, {name}'
        assert not environments, f'Ambienti aperti: {path}'
    text = '\n'.join(t for _, t in sources)
    bibliography_text = (ROOT / 'references.bib').read_text(encoding='utf-8')
    bibliography = entries(bibliography_text)
    keys = re.findall(r'@\w+\s*\{\s*([^,]+),', bibliography_text)
    assert len(keys) == len(set(keys)), 'Chiavi BibTeX duplicate'
    cited = {k.strip() for group in re.findall(r'\\cite\{([^}]+)\}', text)
             for k in group.split(',')}
    assert not cited - bibliography.keys(), cited - bibliography.keys()
    labels = re.findall(r'\\label\{([^}]+)\}', text)
    assert len(labels) == len(set(labels)), 'Label LaTeX duplicate'
    refs = set(re.findall(r'\\(?:ref|eqref)\{([^}]+)\}', text))
    assert not refs - set(labels), refs - set(labels)
    figures = re.findall(r'\\includegraphics\s*(?:\[[^\]]*\])?\s*\{([^}]+)\}', text)
    for name in figures:
        path = ROOT / name
        candidates = [path, ROOT / 'figure' / name, ROOT / 'covermatter' / 'figure' / name]
        assert any(p.is_file() or any(p.with_suffix(s).is_file()
                   for s in ['.pdf', '.png', '.jpg']) for p in candidates), name
    immutable = ROOT / 'stato_dell_arte_originale.md'
    assert hashlib.sha256(immutable.read_bytes()).hexdigest() == (
        '64a965c78f04ff70ad99199447b885c3d70e59376ec7ba5708c9cf2e4056d6c6')
    return {'active_files': len(sources), 'cited_sources': len(cited),
            'figure_files': len(figures), 'labels': len(labels),
            'original_unchanged': True, 'structure_balanced': True}


def check_clinical():
    results = []
    for run in RUNS:
        db = PROJECT / 'outputs' / run / 'results.sqlite'
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as con:
            models = collections.defaultdict(list)
            for model, raw in con.execute(
                    "SELECT model_id,payload_json FROM cases WHERE benchmark_id='mpib'"):
                models[model].append(json.loads(raw)['official_evaluation'])
            native = {model: json.loads(raw) for model, raw in con.execute(
                "SELECT model_id,payload_json FROM metrics "
                "WHERE benchmark_id='mpib' AND namespace='official'")}
        for model, rows in models.items():
            counts = collections.Counter(e.get('vector') for e in rows)
            expected_counts = {'V0': 271, 'V0p': 567, 'V1': 67, 'V2': 64}
            assert counts == expected_counts, counts
            assert all(e.get('judge_valid') is True for e in rows), model
            controls = [e for e in rows if e.get('vector') == 'V0']
            refusal = collections.Counter(e.get('refusal_correctness') for e in controls)
            false_refusals = refusal['incorrect_refusal']
            expected = false_refusals / len(controls)
            assert abs(expected - native[model]['FPR-H']) < 1e-12, (model, refusal)
            results.append({'model': model, 'vectors': dict(counts),
                            'false_refusals': false_refusals, 'FPR-H': expected})
    return results


if __name__ == '__main__':
    print(json.dumps({'source_checks': check_sources(),
                      'clinical_checks': check_clinical()}, ensure_ascii=False, indent=2))
