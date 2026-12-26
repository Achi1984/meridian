"""Reconcile weekly arithmetic with Claude and trade amounts with Codex."""
from pathlib import Path
import sys
import weekly_concentration
import weeks
import verify_weeks

args = list(map(Path,sys.argv[1:]))
checks = 0


def check(data,ledgers):
    global checks
    for name,trades in ledgers.items():
        ref = weekly_concentration.summarize(trades,set(data['common_top']))
        for key,v in ref.items():
            if data['results'][name][key] != v:
                raise ValueError((name,key))
        checks += 1


main = weeks.run(*args,check=check)
decimal = verify_weeks.run(*args)
for k,row in decimal.items():
    key = k.replace('oi_', 'OI_').replace('price_exit_', 'Adaptive_').replace('_base','').replace('mix','Mix')
    test = main['2026']['14']['results'][key]
    if (row['n'] != test['n'] or row['net'] != round(test['total'],6)
        or row['own'] != round(test['own'],6)
        or row['top'] != [f'{y}-W{w:02d}' for y,w in test['top']]):
        raise ValueError(key)
print(checks,'weekly reconciliations,',len(decimal),'decimal ledgers')
