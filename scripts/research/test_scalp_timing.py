from copy import deepcopy
from unittest import TestCase
from unittest.mock import patch
import btc_scalp_paper as bot


class CoverageTest(TestCase):
    def test_legacy_state_timing_boundary_and_retry(self):
        m=bot.M
        old=dict(start=21*m,cursor=25*m,balance=1000.,closed=0,trades=[],nextEntry=0,minutes=4)
        bars={t*m:(100,101,99,100,1) for t in range(35)}
        bars[25*m]=(100,103,99,102,3)
        with patch.object(bot,"candles",return_value=bars),patch.object(bot.time,"time",return_value=30*m/1000):
            state=bot.report(old,30*m)
            stats=state["coverage"]
            self.assertEqual((stats["unclassified"],stats["timely"],stats["delayed"]),(4,2,3))
            self.assertEqual((stats["signals"],stats["entries"]),(1,1))
            before=deepcopy(state)
            self.assertEqual(bot.report(state,30*m),before)
