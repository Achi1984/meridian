"""Read-only replay of one covered SOL interval with prepared market context."""
import sqlite3,argparse
import json
from validate import BAR,Path,from_recorder,replay,signals,summary

def recorded(db,context,start,end):
    origin=context['origin_ms']
    if not isinstance(origin,int) or origin%BAR or start-origin<96*BAR:
        raise ValueError('UTC grid must include BTC history')
    if context['symbol']!='SOLUSDT' or context['reference']!='BTCUSDT':
        raise ValueError('incompatible symbols')
    if context['bar_ms']!=BAR or context['closed_until_ms']<end+BAR:
        raise ValueError('incomplete confirmation history')
    if context['closed_until_ms']!=origin+len(context['bars'])*BAR:
        raise ValueError('closing time')
    if not context['rates'] or 'gaps' not in context:
        raise ValueError('funding context')
    rows=from_recorder(db,start,end)
    counts,positions=replay(signals(rows,origin),context,origin,context['occupied_through_ms'])
    return dict(observed=len(rows),counts=counts,path=positions,summary=summary('recorded',positions))

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('database',type=Path)
    args.add_argument('context',type=Path)
    args.add_argument('start_ms',type=int)
    args.add_argument('end_ms',type=int)
    a=args.parse_args()
    con=sqlite3.connect(a.database.resolve().as_uri()+'?mode=ro',uri=True)
    try:
        con.execute('BEGIN')
        print(json.dumps(recorded(con,json.loads(a.context.read_text()),a.start_ms,a.end_ms)))
    finally:con.close()
