"""Offline hybrid retrieval tests using synthetic inputs."""
import copy
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]
SCRIPTS=ROOT/'skills/research-discovery/scripts'
sys.path.insert(0,str(SCRIPTS))
import fusion
import semantic
import retrieve


class HybridTests(unittest.TestCase):
    def test_no_double_votes_and_stable_ties(self):
        self.assertEqual(fusion.fuse([3,3,1],[1,3]),[1,3])
        self.assertEqual(fusion.fuse([5,6,7],[9,6,8]),[6,5,9,7,8])
        self.assertEqual(fusion.top({2:0,5:8,7:8,9:-1}),[5,7])

    def test_second_view_and_metadata(self):
        class Matrix:
            def __matmul__(self,q):
                return q
        class Encoder:
            def encode(self,values):
                if len(values)==3:
                    return Matrix()
                return [[.01,.9,.05],[.7,.6,.1]]
        docs=[dict(title=t,doi=str(i)) for i,t in enumerate(('Odometry','Radio waves','Unrelated'))]
        original=copy.deepcopy(docs)
        with patch.object(fusion,'cosine_top',side_effect=lambda v:sorted(range(len(v)),key=lambda i:-v[i])):
            rows=list(fusion.rerank(docs,'radar','odometry',Encoder()))
        self.assertEqual(set(p['original_rank'] for p in rows),{1,2,3})
        self.assertEqual({r['doi'] for r in rows},{'0','1','2'})
        self.assertEqual(docs,original)
        self.assertTrue(all(r['retrieval_mode']=='hybrid+abstract' for r in rows))

    def test_fallback_explicit_and_strict(self):
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'papers.json'
            f.write_text(json.dumps(dict(papers=[dict(title='Detecting gestures with radar')])))
            cmd=[sys.executable,'-B',SCRIPTS/'retrieve.py',f,'--query','radar']
            env=dict(os.environ,RD_MODELS=td)
            out=subprocess.run(cmd,text=True,capture_output=True,env=env,check=True)
            self.assertEqual(json.loads(out.stdout)[0]['retrieval_mode'],'bm25')
            self.assertIn('BM25 only',out.stderr)
            self.assertNotEqual(subprocess.run(cmd+['--mode','hybrid'],env=env,capture_output=True).returncode,0)
            self.assertNotEqual(subprocess.run(cmd+['--imwut-abstract',f],env=env,capture_output=True).returncode,0)

    def test_asset_mismatch_never_replaced(self):
        import install_models
        with tempfile.TemporaryDirectory() as td:
            f=Path(td)/'dense.onnx'
            f.write_bytes(b'unknown')
            with patch.object(install_models,'urlopen') as fetch:
                with self.assertRaises(ValueError):
                    install_models.install('dense',Path(td))
                fetch.assert_not_called()
            self.assertEqual(f.read_bytes(),b'unknown')
