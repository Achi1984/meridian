from pathlib import Path
import tempfile
from unittest import TestCase
from unittest.mock import patch
from board97 import render
from launch97 import initial, START


class Board(TestCase):
    @patch('board97.ranking',side_effect=lambda *a:('## V12.96 · Rang',[]))
    def test_isolated_display(self,ranking):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            (root/'board').mkdir()
            s=dict(initial(),observed_until=START)
            def get(endpoint):
                if endpoint.startswith('contents/'):
                    self.assertTrue(endpoint.endswith('v12-corr-5000'))
                    return s
                return dict(workflow_runs=[dict(conclusion='success')])
            page,alerts=render(root,START,get)
            self.assertIn('Equity 5000.00',page)
            self.assertFalse(alerts)
            self.assertTrue(render(root,START+3600001,get)[1])
            ranking.side_effect=lambda *a:('Neuer Titel',[])
            self.assertIn('V12.97',render(root,START,get)[0])
            s['mode']='fixed'
            self.assertTrue(render(root,START,get)[1])
