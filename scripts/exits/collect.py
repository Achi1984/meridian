import concurrent.futures, csv, io, json, time, urllib.request, zipfile, math


def collect(row):
    coin, day = row['coin'], row['day']
    url = f'https://data.binance.vision/data/futures/um/daily/klines/{coin}/1m/{coin}-1m-{day}.zip'
    for i in range(4):
        try:
            with urllib.request.urlopen(url,timeout=25) as response:
                archive = zipfile.ZipFile(io.BytesIO(response.read()))
                content = archive.read(f'{coin}-1m-{day}.csv').decode()
            break
        except Exception:
            if i==3:
                raise
            time.sleep(2**i)
    raw = {int(r[0]):list(map(float,r[1:5])) for r in csv.reader(content.splitlines())
           if r and r[0].isdigit() and float(r[5])>0}
    bars = [raw[(int(row['time'])+60*i)*1000] for i in range(-15,241)]
    for o,h,l,c in bars:
        assert 0<l<=min(o,c)<=max(o,c)<=h and math.isfinite(h)
    for k,key in zip((0,15,60,240),('entry','p15','p60','p240')):
        assert bars[k+15][0]==float(row[key]), (day,coin,key)
    return json.dumps([day,coin,bars],separators=(',',':'))


if __name__=='__main__':
    with open('entries.csv') as f:
        rows = {(r['day'],r['coin']):r for r in csv.DictReader(f)}
    with concurrent.futures.ThreadPoolExecutor(5) as pool, open('bars.jsonl','w') as f:
        for line in pool.map(collect,rows.values()):
            print(line,file=f)
