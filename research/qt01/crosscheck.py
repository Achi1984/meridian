"""Optional checks using the separate pinned Copilot and Claude directories on PYTHONPATH."""
from benchmark import cases
from trader import START, COST
from target import target
from rebalance import rebalance


def compare():
    signals=orders=0
    for key,events in cases():
        cash,units=START,0.
        closes=[]
        prior=None
        for e in events:
            price=e['close']
            closes.append(price)
            if e['next_session'] and e['date'][:7]!=e['next_session'][:7]:
                w=target(closes[-64:])
                if w!=e['next_weight']:
                    raise ValueError((key,e['date'],'target'))
                signals+=int(w is not None)
            elif e['next_weight'] is not None:
                raise ValueError('unexpected signal')
            goal=0. if e['liquidation'] else prior
            if goal!=e['executed_weight']:
                raise ValueError('timing')
            if goal is not None:
                expected=rebalance(cash,units,price,goal,COST[key[1]])
                if any(abs(x-e[name])>1e-7 for x,name in zip(expected,['cash','units','fee'])):
                    raise ValueError((key,e['date'],'execution'))
                orders+=1
            cash,units=e['cash'],e['units']
            prior=e['next_weight']
    print(signals,'signals,',orders,'allocations including final sales')


if __name__=='__main__':
    compare()
