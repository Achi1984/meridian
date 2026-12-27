"""M19.221 correction. Local Tardis first-day samples, no network."""
from pathlib import Path
import hashlib
import io
import sys
import pandas as pd
from test_control240 import archive, guard, ERAS

HERE = Path(__file__).parent
SYMBOLS = ['BTCUSDT','ETHUSDT']


def inspect(raw,day,symbol):
    data = pd.read_csv(io.BytesIO(raw),compression='gzip')
    if not (data.exchange.eq('binance-futures') & data.symbol.eq(symbol)).all():
        raise ValueError('wrong source')
    start = day.value//1000
    data = data[data.timestamp.between(start,start+86400000000,inclusive='left') &
                data.local_timestamp.between(start,start+86400000000,inclusive='left')]
    if not len(data) or not (data.price.gt(0)&data.amount.gt(0)&data.side.isin(['buy','sell'])).all():
        return None
    return len(data)


def run(folder):
    guard()
    expected = pd.read_csv(HERE/'m18hashes.csv').set_index(['day','symbol']).sha256
    out = []
    for period,(start,end) in ERAS.items():
        days = pd.date_range(start,end,freq='MS',inclusive='left')
        for d in days:
            row = dict(period=period,day=str(d.date()))
            for symbol in SYMBOLS:
                guard()
                raw = (folder/f'{d.date()}-{symbol}.csv.gz').read_bytes()
                if hashlib.sha256(raw).hexdigest()!=expected.at[str(d.date()),symbol]:
                    raise ValueError((d,symbol))
                row[symbol] = inspect(raw,d,symbol)
            row['valid_pair'] = all(row[s] for s in SYMBOLS)
            out.append(row)
    report = pd.DataFrame(out)
    for symbol in SYMBOLS:
        spot = archive(symbol[:3],'spot')
        triggers = spot[(spot[4]*100<=spot[1]*97)&spot[5].gt(0)]
        dates = pd.to_datetime(triggers.index,unit='ms').strftime('%Y-%m-%d')
        report[symbol+'_signals'] = report.day.map(dates.value_counts()).fillna(0).astype(int)
        report[symbol] = report[symbol].astype('Int64')
    return report


if __name__=='__main__':
    result = run(Path(sys.argv[1]))
    result.to_csv('sample240.csv',index=False)
    print(result[result.valid_pair].groupby('period').agg({'day':'count',**{k:'sum' for k in result.columns[2:]}}))
