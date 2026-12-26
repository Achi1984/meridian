"""Signal comparison against Claude #2781, artifact 17942440176."""
import numpy as np
import study
import signals

for coin in ['BTC','ETH']:
    df = study.load(coin,[])
    bars = df.resample('4h',label='right').agg({'o':'first','h':'max','l':'min','c':'last'})
    ref = signals.signals(bars.itertuples(index=False,name=None))
    np.testing.assert_array_equal(study.signals(bars).to_numpy(),ref)
    print(coin,len(ref),'rows identical')
