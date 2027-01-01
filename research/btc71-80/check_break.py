"""Optional Copilot comparison. Put break_ref.py from #3558 on PYTHONPATH."""
from random import Random
from break_ref import detect
from lead import signals
from breakout import load80

rng=Random(3554)
for _ in range(1000):
    x=[rng.randint(80,120) for i in range(150)]
    assert signals(x,20,145)==detect(x,20,145)
d=load80('BTC','klines').open.iloc[::288].tolist()
assert signals(d+d[-1:],31,len(d)-4)==detect(d,31,len(d)-4)
print('1000 artificial paths and BTC transfer dates agree')
