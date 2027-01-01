from breakout_ref import signals as reference
from lead import inputs, signals, BTC

p,_=inputs()
args=(p[BTC].tolist(),p.index.get_loc('2024-01-01'),p.index.get_loc('2024-12-31'))
actual=signals(*args)
if actual!=reference(*args):
    raise ValueError('signal mismatch')
print(len(actual),'signals confirmed')
