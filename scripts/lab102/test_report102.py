from unittest import TestCase
from unittest.mock import patch
from report102 import FIRST,MARCH,rotations
from sim102 import preprocess,simulate
from test_sim102 import one


class Selection(TestCase):
    def test_strict_cutoff(self):
        with patch('report102.choose',return_value=['ENA']) as choose:
            result=rotations(None)
        self.assertEqual(len(result),9)
        self.assertEqual(choose.call_args_list[0].args,(None,FIRST,MARCH))
        for month,call in zip(result,choose.call_args_list):
            self.assertEqual(month,call.args[-1])

    def test_rotation_and_limit(self):
        data={c:one() for c in 'ABCDEF'}
        p=preprocess(data)
        x=simulate(p,97,132,data,None,'taker',{97:['A'],98:['B']})
        self.assertEqual(x['n'],1)
        self.assertEqual(simulate(p,97,132,data,None,'taker',{97:[]})['orders'],0)
        self.assertEqual(simulate(p,97,132,data,None,'taker')['orders'],5)
