"""Fetch 08:25 and 08:40 snapshots. The earlier point predates #2299's OI slice."""
import csv, io, json, zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from collect import fetch


def interest(r):
    day, coin, t = r['day'], r['coin'], int(r['time'])
    url = f'https://data.binance.vision/data/futures/um/daily/metrics/{coin}/{coin}-metrics-{day}.zip'
    archive = zipfile.ZipFile(io.BytesIO(fetch(url)))
    content = archive.read(archive.namelist()[0]).decode('utf-8-sig')
    wanted = [t-21*60,t-6*60]
    values = {}
    for line in csv.DictReader(content.splitlines()):
        ts = int(datetime.fromisoformat(line['create_time']).replace(tzinfo=timezone.utc).timestamp())
        if ts in wanted and line['sum_open_interest']:
            assert ts not in values
            v = float(line['sum_open_interest'])
            if v>0 and v<float('inf'):
                values[ts] = v
    return json.dumps([t,coin,values],sort_keys=True)


if __name__=='__main__':
    with open('trend.csv') as f, ThreadPoolExecutor(5) as pool, open('interest.jsonl','w') as dst:
        for line in pool.map(interest,csv.DictReader(f)):
            print(line,file=dst)
