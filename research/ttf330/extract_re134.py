"""Reproduce the QT01 RE134 sleeve, then mark every Monday at 00:00 UTC.
In a full Achi1984/meridian clone, from the output directory:
git show ebcc356fabcc8023e0045d1e49bb78a7d7af654f:research/ts61/daily.csv.gz >daily.csv.gz
git show 552386e5c434e579e79875c9603f4d4d57c70ee1:research/qt81-100/marks.csv >marks.csv
python extract_re134.py

Reference research/qt01/trader.py in the latter commit. Model net USD,
late era, lag one session. QT01 monthly 5% vol overlay, no leverage.
ETF Friday or holiday mark is not an executable Monday midnight quote.
"""
import csv
import gzip
from datetime import date, timedelta
from hashlib import sha256
from pathlib import Path
from statistics import stdev


def nav(scenario, fee):
    with gzip.open('daily.csv.gz', 'rt') as f:
        prices = [(date.fromisoformat(r['date']), float(r['RE134']))
                  for r in csv.DictReader(f) if r['era'] == 'late'
                  and r['lag'] == '1' and r['cost'] == scenario]
    days, px = zip(*prices)
    if list(days) != sorted(set(days)):
        raise ValueError('bad calendar')
    cash, units = 1000., 0.
    result = {}
    for i, (day, p) in enumerate(prices):
        if i >= 64 and day.month != days[i-1].month or i == len(days)-1:
            vol = stdev(px[j]/px[j-1]-1 for j in range(i-63, i))*252**.5
            w = 0. if i == len(days)-1 else min(1., .05/vol) if vol else 1.
            gap = (cash + units*p)*w - units*p
            trade = gap/(1+w*(fee if gap >= 0 else -fee))
            cash -= trade + fee*abs(trade)
            units += trade/p
        result[day] = cash + units*p
    return result


def main():
    for path, digest in [('daily.csv.gz', '2477a3cfa5f58cb9128e526746448cf2d659a8573cf24ec72157a0d06020b028'),
                         ('marks.csv', '11c3a3e433a5c3ae82327f4cd7f92cebc784857f3d2b327de8dec9feeabfc3ef')]:
        if sha256(Path(path).read_bytes()).hexdigest() != digest:
            raise ValueError(path)
    series = {'base': nav('base', .001), 'stress': nav('stress', .0025)}
    if series['base'].keys() != series['stress'].keys():
        raise ValueError('calendar mismatch')
    with open('marks.csv') as f:
        refs = [r for r in csv.DictReader(f) if r['lag'] == '1']
    for row in refs:
        s = series[row['cost']]
        a, b = [date.fromisoformat(row[k]) for k in ('start_mark','end_mark')]
        if abs(s[b]/s[a]-1-float(row['RE134'])) > 1e-10:
            raise ValueError(row)
    if len(refs) != 106:
        raise ValueError('reference coverage')
    d = date(2022,1,3)
    week = timedelta(days=7)
    days = series['base'].keys()
    def mark(at):
        last = max(x for x in days if x < at)
        if (at-last).days not in (3,4):
            raise ValueError(at)
        return last
    with open('re134.csv', 'w') as f:
        writer = csv.writer(f, lineterminator='\n')
        writer.writerow(['monday','base','stress','start_mark','end_mark'])
        while d+week <= max(days):
            a,b = mark(d),mark(d+week)
            writer.writerow([d, *(s[b]/s[a]-1 for s in series.values()), a,b])
            d += week


if __name__ == '__main__':
    main()
