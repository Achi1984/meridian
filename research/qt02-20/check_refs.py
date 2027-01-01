"""Optional independent implementations supplied through PYTHONPATH."""
import math
from study import cases, START, warnings, ledger, stats
from warnings_ref import counts
from ledger_ref import stats as reference


def main():
    n = 0
    for key,events in cases():
        i = next(i for i,e in enumerate(events) if e['signal_date'])
        x = [START]+[e['equity'] for e in events[i:]]
        s = warnings(x)
        if tuple(s[k] for k in ('intervals','down','warned','hits','recovery_days'))!=counts(x):
            raise ValueError(key)
        n += 1
    for series in ledger():
        expected = reference(series.tolist())
        if len(expected)!=4 or any(not math.isclose(x,y,abs_tol=1e-10)
                                  for x,y in zip(expected,stats(series).values())):
            raise ValueError('ALGO reference mismatch')
    print(n,'warning paths and two cost scenarios agree')


if __name__=='__main__':
    main()
