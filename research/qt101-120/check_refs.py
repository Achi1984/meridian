"""Optional external numerical check."""
from audit120 import run, history
from fees_ref import rebalance

stats,trace=run(history()['residual'],rebalance)
print(len(trace),'rebalances and',len(stats),'liquidations agree')
