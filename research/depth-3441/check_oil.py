"""Isolated test using mt_history from 5255565d, no downloads."""
import sys
import types
from unittest.mock import patch
import pandas as pd

sys.modules['yfinance'] = types.ModuleType('yfinance')
import mt_history as h

dates = pd.date_range('2020-04-20', periods=3)
prices = pd.DataFrame({'CL':[10., -5., 10.]}, index=dates)
with patch.object(h.mt,'MARKETS',{'CL':'CL=F'}), \
     patch.object(h.mt,'target_weights',return_value={'CL':.1}), \
     patch.object(h,'SIM_FROM',dates[0]), patch.object(h,'SIM_TO',dates[-1]):
    curve=h.simulate(prices,prices,cost_mult=0.)
    pd.testing.assert_series_equal(curve,pd.Series([1.,.85,.85],index=dates),check_freq=False)
    print(curve)
