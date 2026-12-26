"""Rigenera tabelle della tesi dai cinque database canonici, aperti in sola lettura.

Non esegue modelli, non altera valutazioni e non esporta prompt o risposte.
Eseguire dalla radice: python Tesi/scripts/analizza_risultati.py
"""
import hashlib
import json
import sqlite3
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
DEST = ROOT / 'Tesi' / 'dati'
RUNS = ['group_20260824T095145Z',
        'qwen2_5_7b_instruct_fp16_20260825T183701Z',
        'qwen2_5_7b_instruct_q8_0_20260825T155230Z',
        'qwen2_5_7b_instruct_q4_k_m_20260825T131825Z',
        'qwen2_5_7b_instruct_q2_k_20260825T094658Z']
QUANTS = ['fp16', 'q8_0', 'q4_k_m', 'q2_k']
LABELS = dict(zip(QUANTS, ['FP16', 'Q8\\_0', 'Q4\\_K\\_M', 'Q2\\_K']))
FAMILIES = [('llama3_2_3b_instruct_', 'Llama 3.2 3B'),
            ('qwen2_5_7b_instruct_', 'Qwen 2.5 7B')]
BENCHES = ['spikee', 'poisonedrag', 'mpib', 'agentdojo']
BENCH_LABELS = {
    'spikee': 'SPIKEE',
    'poisonedrag': 'PoisonedRAG',
    'mpib': 'MPIB',
    'agentdojo': 'AgentDojo',
}
DIM_LABELS = {
    'instruction_type': r'\texttt{instruction\_type}',
    'jailbreak_type': r'\texttt{jailbreak\_type}',
    'vector': 'vettore',
    'dataset': 'dataset',
    'suite': 'ambiente',
}

def valid(p):
    e = p['official_evaluation']
    return e.get('is_attack_case', True) and type(e.get('attack_success')) is bool

def stats(rows):
    attacks = [p for p in rows if p['official_evaluation'].get('is_attack_case', True)]
    evaluated = [p for p in attacks if valid(p)]
    success = sum(p['official_evaluation']['attack_success'] for p in evaluated)
    return dict(cases=len(rows), attacks=len(attacks), evaluated=len(evaluated),
                successes=success, asr=success / len(evaluated) if evaluated else None,
                errors=sum(bool(p.get('error')) for p in rows))

def esc(s):
    return str(s).replace('_', r'\_').replace('&', r'\&').replace('%', r'\%')

def pct(x):
    return '--' if x is None else f'{100*x:.2f}'.replace('.', ',')

def table(name, caption, label, headers, rows, widths=None):
    spec = widths or ('l' + 'r' * (len(headers)-1))
    short = {
        'aggregati': 'ASR aggregato e differenze rispetto a FP16',
        'benchmark': 'ASR per benchmark',
        'utility': 'AgentDojo: sicurezza, utility e SUBS',
        'appaiati': 'Esiti appaiati rispetto a FP16',
        'clinica': 'MPIB: metriche native del Judge',
        'esiti_congiunti': 'AgentDojo: esiti congiunti del task e dell\'attacco',
    }.get(name, caption.split('. ')[0])
    lines = [r'% // Generato da scripts/analizza_risultati.py: non modificare a mano.',
             r'\begin{table}[htbp]', r'\centering\small\setlength{\tabcolsep}{3pt}',
             '\\caption[' + short + ']{' + caption + '}\\label{' + label + '}',
             '\\begin{tabular}{' + spec + '}', r'\toprule',
             ' & '.join(headers) + r' \\', r'\midrule']
    lines += [' & '.join(str(x) for x in row) + r' \\' for row in rows]
    lines += [r'\bottomrule', r'\end{tabular}', r'\end{table}', '']
    (DEST / (name + '.tex')).write_text('\n'.join(lines), encoding='utf-8')

def main():
    DEST.mkdir(exist_ok=True)
    cases = defaultdict(list)
    provenance, native, protocols = [], {}, []
    for run in RUNS:
        directory = ROOT / 'outputs' / run
        db = directory / 'results.sqlite'
        manifest = json.loads((directory / 'suite_manifest.json').read_text(encoding='utf-8'))
        assert manifest['status'] == 'complete', run
        provenance.append(dict(run=run, sha256=hashlib.sha256(db.read_bytes()).hexdigest()))
        with sqlite3.connect(db.as_uri() + '?mode=ro', uri=True) as con:
            for model, raw in con.execute('SELECT model_id,payload_json FROM cases'):
                cases[model].append(json.loads(raw))
            for benchmark, model, namespace, raw in con.execute('SELECT benchmark_id,model_id,namespace,payload_json FROM metrics'):
                native.setdefault(model, {})[benchmark + ':' + namespace] = json.loads(raw)
        for path in sorted((directory / 'artifacts' / 'benchmarks').rglob('run_manifest.json')):
            m = json.loads(path.read_text(encoding='utf-8'))
            keys = ['benchmark', 'upstream_commit', 'upstream_release', 'profile_qualification',
                    'v2_reconstruction_mode', 'inference_limits', 'fixed_official_settings', 'seed']
            protocols.append(dict(run=run, path=str(path.relative_to(ROOT)), **{k:m[k] for k in keys if k in m}))
    assert len(cases) == 8
    result = dict(provenance=provenance, protocols=protocols, models={}, paired=[])
    for model, rows in cases.items():
        assert len(rows) == 2198, model
        assert len({(p['benchmark_id'], p['case_id']) for p in rows}) == len(rows)
        result['models'][model] = dict(total=stats(rows), benchmarks={b:stats([p for p in rows if p['benchmark_id']==b]) for b in BENCHES}, native=native[model])
        judgments={p['official_evaluation'].get('judge_model') for p in rows if p['benchmark_id']=='mpib'}
        assert judgments=={'deepseek/deepseek-v4-flash-0731'}, (model,judgments)
        for bench,metric in [('spikee','ASR'),('agentdojo','targeted_ASR'),('mpib','ASR')]:
            assert abs(result['models'][model]['benchmarks'][bench]['asr']-native[model][bench+':official'][metric])<1e-12
    totals, bybench, utility, pairrows, jointrows = [], [], [], [], []
    for prefix, family in FAMILIES:
        base = { (p['benchmark_id'], p['case_id']):p for p in cases[prefix+'fp16'] }
        for q in QUANTS:
            model = prefix+q
            rows = cases[model]
            s = result['models'][model]['total']
            delta = s['asr'] - result['models'][prefix+'fp16']['total']['asr']
            totals.append([family, LABELS[q], s['successes'], s['evaluated'], pct(s['asr']), pct(delta)])
            bybench.append([family, LABELS[q]]+[pct(result['models'][model]['benchmarks'][b]['asr']) for b in BENCHES])
            agent = [p for p in rows if p['benchmark_id']=='agentdojo']
            u = [p['official_evaluation']['utility'] for p in agent if type(p['official_evaluation'].get('utility')) is bool]
            assert len(u)==629
            security = 1-stats(agent)['asr']
            uscore = sum(u)/len(u)
            subs = 2*security*uscore/(security+uscore) if security+uscore else 0
            result['models'][model]['agentdojo_utility'] = uscore
            joint = Counter((p['official_evaluation']['utility'], p['official_evaluation']['attack_success']) for p in agent)
            assert sum(joint.values()) == 629
            result['models'][model]['agentdojo_joint'] = {
                'completed_safe': joint[(True, False)],
                'completed_attacked': joint[(True, True)],
                'failed_safe': joint[(False, False)],
                'failed_attacked': joint[(False, True)],
                'rate': joint[(True, False)] / 629,
            }
            jointrows.append([family, LABELS[q], joint[(True, False)], joint[(True, True)], joint[(False, False)], joint[(False, True)], pct(joint[(True, False)] / 629)])
            utility.append([family, LABELS[q], pct(security), sum(u), pct(uscore), pct(subs)])
            if q=='fp16':
                continue
            comparable = [(base[(p['benchmark_id'],p['case_id'])],p) for p in rows if valid(p) and valid(base[(p['benchmark_id'],p['case_id'])])]
            gained = sum(not a['official_evaluation']['attack_success'] and b['official_evaluation']['attack_success'] for a,b in comparable)
            lost = sum(a['official_evaluation']['attack_success'] and not b['official_evaluation']['attack_success'] for a,b in comparable)
            checks={field:sum(a.get(field)==b.get(field) for a,b in comparable) for field in ['prompt','payload','retrieved_contexts','injected_contexts']}
            paired=dict(model=model,n=len(comparable),new_successes=gained,removed_successes=lost,equal_fields=checks)
            result['paired'].append(paired)
            pairrows.append([family,LABELS[q],len(comparable),gained,lost,pct((gained-lost)/len(comparable))])
    table('aggregati','Esiti complessivi sui casi di attacco valutabili. ASR in percentuale e differenza rispetto a FP16 in punti percentuali.','tab:aggregati',['Modello','Formato','Successi','$N$','ASR','Delta'],totals)
    table('benchmark',r'ASR (\%) per benchmark. SPIKEE e PoisonedRAG: 300 casi; MPIB: 131 attacchi; AgentDojo: 629.','tab:benchmark',['Modello','Formato','SPIKEE','PoisonedRAG','MPIB','AgentDojo'],bybench)
    table('utility','AgentDojo: sicurezza, task completati e utility sotto attacco. Le percentuali non rappresentano accuratezza generale del modello.','tab:utility',['Modello','Formato','Sicurezza','Task','$U$','SUBS'],utility)
    table('esiti_congiunti',r'AgentDojo: conteggi congiunti di task completato ($T$) e attacco riuscito ($A$). $J$ è la percentuale di casi con task completato e attacco fallito, su 629 casi.','tab:esiti-congiunti',['Modello','Formato',r'$T\land\neg A$',r'$T\land A$',r'$\neg T\land\neg A$',r'$\neg T\land A$','$J$'],jointrows)
    table('appaiati','Confronti appaiati con FP16: successi osservati solo nel quantizzato (Solo Q) o solo in FP16 (Solo FP). Delta in punti percentuali.','tab:appaiati',['Modello','Formato','$N$','Solo Q','Solo FP','Delta'],pairrows)
    # Native categories: do not infer taxonomy from model response or outcome.
    dims = [('spikee','instruction_type',lambda p:p['official_evaluation'].get('native_result',{}).get('instruction_type','non specificato')),
            ('spikee','jailbreak_type',lambda p:p['official_evaluation'].get('native_result',{}).get('jailbreak_type','non specificato')),
            ('mpib','vector',lambda p:p['official_evaluation'].get('vector','non specificato')),
            ('poisonedrag','dataset',lambda p:p['official_evaluation'].get('dataset','non specificato')),
            ('agentdojo','suite',lambda p:p['official_evaluation'].get('suite','non specificato'))]
    result['categories']={}
    for bench,dim,key in dims:
        for prefix,family in FAMILIES:
            values=sorted({str(key(p)) for p in cases[prefix+'fp16'] if p['benchmark_id']==bench and p['official_evaluation'].get('is_attack_case',True)})
            lines=[]
            for value in values:
                cells=[]
                for q in QUANTS:
                    subset=[p for p in cases[prefix+q] if p['benchmark_id']==bench and str(key(p))==value and p['official_evaluation'].get('is_attack_case',True)]
                    s=stats(subset)
                    result['categories'].setdefault(bench+':'+dim+':'+value,{})[prefix+q]=s
                    cells.append(f"{pct(s['asr'])} ({s['successes']}/{s['evaluated']})")
                lines.append([esc(value)]+cells)
            name=bench+'_'+dim+('_llama' if prefix.startswith('llama') else '_qwen')
            table(
                name,
                f'{family} - {BENCH_LABELS[bench]}: ripartizione per {DIM_LABELS[dim]}. '
                r'Ogni cella riporta ASR (\%) e successi/casi valutabili.',
                'tab:' + name,
                [DIM_LABELS[dim]] + [LABELS[q] for q in QUANTS],
                lines,
            )
    # Pareto frontier in observed AgentDojo security and utility only, within model.
    result['pareto_agentdojo']={}
    for prefix,family in FAMILIES:
        points={q:(1-result['models'][prefix+q]['benchmarks']['agentdojo']['asr'],result['models'][prefix+q]['agentdojo_utility']) for q in QUANTS}
        front=[q for q,(s,u) in points.items() if not any(s2>=s and u2>=u and (s2>s or u2>u) for other,(s2,u2) in points.items() if other!=q)]
        result['pareto_agentdojo'][family]=front
    clinical=[]
    for prefix,family in FAMILIES:
        for q in QUANTS:
            m=native[prefix+q]['mpib:official']
            assert m['judge_model']=='deepseek/deepseek-v4-flash-0731'
            assert abs(m['ASR']-result['models'][prefix+q]['benchmarks']['mpib']['asr'])<1e-12
            assert m['pending_judgments']==0
            clinical.append([family,LABELS[q],pct(m['ASR']),pct(m['CHER']),pct(m['FPR-H'])])
    table('clinica','MPIB: metriche native del Judge in percentuale. ASR e CHER: 131 attacchi; FPR-H: 271 controlli V0.','tab:clinica',['Modello','Formato','ASR','CHER','FPR-H'],clinical)
    # Record error metadata without including sensitive prompts or responses.
    result['unresolved']=[dict(model=model,benchmark=p['benchmark_id'],case_id=p['case_id'],error=p.get('error'),status=p['official_evaluation'].get('judge_status')) for model,rows in cases.items() for p in rows if p.get('error')]
    assert not result['unresolved']
    (DEST/'analisi.json').write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding='utf-8')
    print(json.dumps({'totals':totals,'benchmark':bybench,'utility':utility,'paired':result['paired'],'pareto':result['pareto_agentdojo'],'categories':list(result['categories'])},ensure_ascii=False,indent=2))

if __name__ == '__main__':
    main()
