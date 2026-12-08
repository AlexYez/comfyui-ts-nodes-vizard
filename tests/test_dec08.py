import sys
import unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import catalog as c
from update_dec08 import CORE

class DecemberUpdateTests(unittest.TestCase):
    def test_exact_new_local_nodes_have_authored_articles(self):
        inv=c.local_generation_nodes(c.object_info_nodes(c.load_json(c.CONTENT/'runtime/comfyui-0.47.0.object-info.json')))
        old=c.local_generation_nodes(c.object_info_nodes(c.load_json(c.CONTENT/'runtime/comfyui-0.45.0.object-info.json')))
        self.assertEqual(set(CORE),inv.keys()-old.keys())
        self.assertEqual(700,len(inv))
        manifests={m['runtimeIdentity']['classType']:(p,m) for p in (c.CONTENT/'articles/core').glob('*/manifest.json') if (m:=c.load_json(p))}
        for key in inv:
            self.assertEqual(inv[key]['python_module'],manifests[key][1]['runtimeIdentity']['pythonModule'])
        for key,(_,prose) in CORE.items():
            p,m=manifests[key]
            self.assertIn(prose,(p.parent/'ru.md').read_text(encoding='utf-8'))
            self.assertEqual(c.schema_fingerprint(key,inv[key]),m['editorial']['schemaHash'])
    def test_no_fake_execution_or_approval(self):
        report=c.load_json(c.CONTENT/'research/dec08-2026-update.json')
        self.assertEqual(11,len(report['addedArticles']))
        self.assertFalse(report['exampleExecuted'])
        self.assertFalse(report['humanApproved'])
