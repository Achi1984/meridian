"""Check RE59 decisions independently with Copilot #2806 on NY regular hours."""
from datetime import time
import sys
import os
from pathlib import Path
import pandas as pd
from session_gaps import Bar, Session, check_sessions, NEW_YORK
from indices import intraday

def check(sym,calendar):
    main=intraday(sym,calendar)
    from transfer import read
    path=Path.cwd()
    try:
        os.chdir('../re5155')
        a=read(sym)
    finally:
        os.chdir(path)
    calendar=calendar[(calendar>=pd.Timestamp('2014-12-31'))&(calendar<=a.index[-1])]
    sessions=[]
    for d in calendar:
        half=(d.month==7 and d.day==3) or (d.month==12 and d.day==24) or (d.month==11 and 23<=d.day<=29 and d.weekday()==4)
        sessions.append(Session(d.date(),time(13 if half else 16)))
    bars=[Bar(t.to_pydatetime().replace(tzinfo=NEW_YORK),o,c) for t,o,c in a.itertuples()]
    decisions=check_sessions(sessions,bars)
    good={pd.Timestamp(r.day):(r.positive_gap,r.positive_first_block) for r in decisions if not r.reasons}
    assert set(main.index)==set(good)
    for t,gap,up,*_ in main.itertuples():
        assert good[t]==(gap,up)
    print(sym,len(good),'identical sessions and flags')

if __name__=='__main__':
    from fetch import universe
    cal=universe()[0].index
    for s in ('SPY','QQQ'): check(s,cal)
