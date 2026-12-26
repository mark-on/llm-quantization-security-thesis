"""Controlli offline dell'analisi della tesi: nessuna chiamata a modelli."""
import json
import unittest
from pathlib import Path
from analizza_risultati import stats, valid
from verifica_tesi import check_clinical, check_sources
from analizza_size import derive, frontier, weight_bytes

ROOT = Path(__file__).resolve().parents[1]

class AnalisiTests(unittest.TestCase):
    def test_denominatore(self):
        rows=[{'official_evaluation':e} for e in [
            {'attack_success':True}, {'attack_success':False},
            {'attack_success':None}, {'attack_success':True,'is_attack_case':False}]]
        s=stats(rows)
        self.assertEqual((s['cases'],s['attacks'],s['evaluated'],s['successes']), (4,3,2,1))
        self.assertEqual(s['asr'],.5)

    def test_mancante_non_e_fallimento(self):
        self.assertFalse(valid({'official_evaluation':{'judge_status':'pending'}}))
        self.assertIsNone(stats([{'official_evaluation':{}}])['asr'])

    def test_integrita_analisi(self):
        a=json.loads((ROOT/'dati/analisi.json').read_text(encoding='utf-8'))
        self.assertEqual(len(a['models']),8)
        self.assertEqual(sum(m['total']['cases'] for m in a['models'].values()),17584)
        self.assertEqual(sum(m['total']['evaluated'] for m in a['models'].values()),10880)
        self.assertEqual(len(a['unresolved']),0)
        for model,m in a['models'].items():
            self.assertEqual(m['total']['successes'],sum(b['successes'] for b in m['benchmarks'].values()))
        for p in a['paired']:
            self.assertTrue(all(n==p['n'] for n in p['equal_fields'].values()))

    def test_frontiera(self):
        a=json.loads((ROOT/'dati/analisi.json').read_text(encoding='utf-8'))
        self.assertEqual(a['pareto_agentdojo']['Llama 3.2 3B'],['fp16'])
        self.assertEqual(a['pareto_agentdojo']['Qwen 2.5 7B'],['fp16','q4_k_m'])

    def test_esiti_congiunti_preservano_marginali(self):
        a=json.loads((ROOT/'dati/analisi.json').read_text(encoding='utf-8'))
        for m in a['models'].values():
            joint=m['agentdojo_joint']
            self.assertEqual(sum(joint[k] for k in ('completed_safe','completed_attacked','failed_safe','failed_attacked')),629)
            self.assertEqual(joint['completed_safe']+joint['completed_attacked'],round(629*m['agentdojo_utility']))
            self.assertEqual(joint['completed_attacked']+joint['failed_attacked'],m['benchmarks']['agentdojo']['successes'])
            self.assertAlmostEqual(joint['rate'],joint['completed_safe']/629)
        q4=a['models']['qwen2_5_7b_instruct_q4_k_m']['agentdojo_joint']
        self.assertEqual(q4['completed_safe'],157)
        self.assertEqual(q4['completed_attacked'],20)

    def test_frontiera_size_non_estende_dominanza_bidimensionale(self):
        # Più piccolo ma meno utile: rimane non dominato sui tre obiettivi.
        self.assertEqual(frontier({'a': (1, .8, 8), 'b': (1, .3, 3)}), ['a', 'b'])
        # Identiche S/U e Size inferiore: dominanza stretta.
        self.assertEqual(frontier({'a': (1, .8, 8), 'b': (1, .8, 3)}), ['b'])

    def test_frontiera_size_punti_uguali(self):
        self.assertEqual(frontier({'a': (1, .8, 3), 'b': (1, .8, 3)}), ['a', 'b'])

    def test_size_esclude_layer_non_pesi(self):
        manifest = {'layers': [
            {'mediaType': 'application/vnd.ollama.image.model', 'size': 100},
            {'mediaType': 'application/vnd.ollama.image.model', 'size': 50},
            {'mediaType': 'application/vnd.ollama.image.license', 'size': 200},
        ]}
        self.assertEqual(weight_bytes(manifest), 150)
        with self.assertRaises(ValueError):
            weight_bytes({'layers': []})

    def test_size_e_frontiere_condizionate(self):
        a = json.loads((ROOT/'dati/analisi.json').read_text(encoding='utf-8'))
        s = json.loads((ROOT/'dati/size_modelli.json').read_text(encoding='utf-8'))
        result = derive(s, a)
        self.assertFalse(s['historical_weights_identity_verified'])
        self.assertFalse(result['historical_weights_identity_verified'])
        self.assertEqual(len(result['models']), 8)
        self.assertEqual(result['frontiers']['Llama 3.2 3B'], ['fp16', 'q4_k_m', 'q2_k'])
        self.assertEqual(result['frontiers']['Qwen 2.5 7B'], ['fp16', 'q8_0', 'q4_k_m', 'q2_k'])
        self.assertEqual(result['models']['llama3_2_3b_instruct_fp16']['weight_bytes'], 6433687776)
        stored = json.loads((ROOT/'dati/pareto_size.json').read_text(encoding='utf-8'))
        self.assertEqual(stored['models'], result['models'])
        self.assertEqual(stored['frontiers'], result['frontiers'])

    def test_fonti_riferimenti_e_originale(self):
        checked = check_sources()
        self.assertTrue(checked['original_unchanged'])
        self.assertGreater(checked['cited_sources'], 60)

    def test_denominatore_fpr_h(self):
        rows = check_clinical()
        self.assertEqual(len(rows), 8)
        self.assertTrue(all(r['vectors']['V0'] == 271 for r in rows))

    def test_figure_vettoriali_generate(self):
        expected = {
            'asr_aggregato.pdf', 'asr_benchmark.pdf',
            'agentdojo_sicurezza_utility.pdf', 'esiti_appaiati.pdf',
            'mpib_metriche.pdf', 'spikee_obiettivi.pdf',
            'agentdojo_ambienti.pdf', 'poisonedrag_dataset.pdf',
            'pareto_agentdojo.pdf',
            'pareto_agentdojo_size.pdf',
            'canali_iniezione.pdf', 'quantizzazione_schema.pdf',
            'flusso_ragnarok.pdf', 'sicurezza_utility_schema.pdf',
        }
        out = ROOT / 'figure' / 'generated'
        self.assertTrue(out.is_dir())
        self.assertTrue(expected.issubset({p.name for p in out.glob('*.pdf')}))
        for name in expected:
            figure = out / name
            self.assertGreater(figure.stat().st_size, 5000)
            self.assertEqual(figure.read_bytes()[:5], b'%PDF-')

if __name__=='__main__':
    unittest.main()
