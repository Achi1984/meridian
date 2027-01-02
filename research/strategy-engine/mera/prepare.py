"""Rebuild the weekly panel from PR 3944 and verified spot archives."""
import csv
import hashlib
import sys
from datetime import date, timedelta
from pathlib import Path
from statistics import mean
from zipfile import ZipFile

DAY = timedelta(days=1)
WEEK = 7 * DAY
ROOT = Path(__file__).resolve().parent


def calendar(year):
    first = date(year, 1, 1)
    first += DAY * (-first.weekday() % 7)
    return [first + WEEK*i for i in range(47)]


def load(source, cache):
    frames, btc = {}, {}
    for line in (ROOT/'sources.sha256').read_text().splitlines():
        digest, name = line.split()
        path = (cache if name.endswith('.zip') else source) / name
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError(name)
        if path.suffix == '.csv':
            with path.open() as f:
                rows = csv.DictReader(f)
                index = rows.fieldnames[0]
                data = frames[path.stem] = {}
                for row in rows:
                    d = date.fromisoformat(row[index])
                    if d in data:
                        raise ValueError(d)
                    data[d] = row
            continue
        start = date.fromisoformat(path.stem[-7:]+'-01')
        stop = (start + 32*DAY).replace(day=1)
        scale = 1000000 if start.year >= 2025 else 1000
        stamp = (start-date(1970,1,1)).days * 86400 * scale
        with ZipFile(path) as archive, archive.open(path.stem+'.csv') as stream:
            for i in range((stop-start).days*1440):
                fields = stream.readline().split(b',')
                if int(fields[0]) != stamp or int(fields[6]) != stamp+60*scale-1:
                    raise ValueError((name,i))
                if i % 1440 == 1439:
                    day = start + i//1440*DAY
                    if day in btc or not 0 < float(fields[4]) < float('inf'):
                        raise ValueError(day)
                    btc[day] = float(fields[4])
                stamp += 60*scale
            if stream.readline():
                raise ValueError('extra minutes')
    return frames, btc


def state(btc, monday):
    def sma(end):
        return mean(btc[end-i*DAY] for i in range(200))
    last = monday-DAY
    now = sma(last)
    return ('oben' if btc[last] > now else 'unten') + (
        '+' if now > sma(last-28*DAY) else '-')


def panel(frames, btc):
    nav = frames['nav']
    for year in range(2024,2027):
        for i, d in enumerate(calendar(year)):
            m, r = frames['market330'][d], frames['re134'][d]
            if not date.fromisoformat(r['start_mark']) < d <= date.fromisoformat(r['end_mark']) < d+WEEK:
                raise ValueError('RE134 calendar')
            row = [d, state(btc,d) if i>=26 else '', m['open_start']]
            for bp, suffix, key in [('7','','base'),('21','3','stress')]:
                change = float(nav[d+6*DAY][bp])/float(nav[d-DAY][bp])-1
                row.extend([change,m['ALGO'+suffix],m['WLD'+suffix],r[key]])
            yield row


if __name__ == '__main__':
    data = load(*map(Path,sys.argv[1:]))
    writer = csv.writer(sys.stdout,lineterminator='\n')
    writer.writerow('week phase open TTF135 ALGO WLD RE134 TTF135_s ALGO_s WLD_s RE134_s'.split())
    writer.writerows(panel(*data))
