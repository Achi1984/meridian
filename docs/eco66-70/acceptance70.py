"""Repeat the synthetic acceptance suite, record actual assertions and counts."""
from pathlib import Path
import json,subprocess,sys,unittest
from durable70 import require
ROOT=Path(__file__).resolve().parents[1]
def run():
    counts={}
    for name in ('test_durable70','test_race68','test_reconcile69'):
        suite=unittest.defaultTestLoader.loadTestsFromName(name)
        result=unittest.TextTestRunner(verbosity=0).run(suite)
        require(result.wasSuccessful() and not result.skipped and result.testsRun>0,'failed suite')
        counts[name]=result.testsRun
    def old(script):
        return subprocess.check_output([sys.executable,'-B',script],cwd=ROOT/'end65')
    stress=json.loads(old('stress65.py'))
    require(stress==json.loads((ROOT/'end65/results65.json').read_text()),'regression')
    refs=int(old('references65.py'))
    require(refs==27,'archived tests')
    return dict(tests=counts,prior_simulations=stress['matched'],prior_references=refs,
                scope='SYNTHETIC_LOCAL',external_review=False,release=False)
if __name__=='__main__':print(json.dumps(run(),indent=2))
