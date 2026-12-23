"""Public historical data for #2276, never touches any account."""
import csv
import hashlib
import io
import json
import time
import urllib.request
import zipfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import exchange_calendars as xc
import yfinance as yf

NY = ZoneInfo('America/New_York')
end = datetime(2026,12,22,tzinfo=timezone.utc)
cal = xc.get_calendar('XNYS')
sessions = {str(d.date()):cal.session_close(d).tz_convert('America/New_York').strftime('%H:%M')
            for d in cal.sessions_in_range('2025-01-01','2026-12-21')}
data = dict(sessions=sessions)
for sym in ('NQ','ES'):
    for step,days in [(15,56),(60,721)]:
        key = f'{sym}{step}'
        data[key] = {}
        for attempt in range(3):
            try:
                df = yf.Ticker(sym+'=F').history(start=end-timedelta(days=days),end=end,
                    interval=f'{step}m',auto_adjust=False,actions=False,raise_errors=True)
                for t,r in df.iterrows():
                    if r.Open>0 and r.Close>0:
                        data[key][int(t.timestamp())] = [float(r.Open),float(r.Close)]
                break
            except Exception as e:
                print(str(e)[:160])
                time.sleep(2)
        print(key,len(data[key]))
for coin in ('BTC','ETH'):
    key = coin+'USDT'
    data[coin] = {}
    for stamp in ([f'{y}-{m:02}' for y in (2025,2026) for m in range(1,13) if (y,m)!=(2026,12)]
                  + [f'2026-12-{i:02}' for i in range(1,22)]):
        period = 'monthly' if len(stamp)==7 else 'daily'
        url = f'https://data.binance.vision/data/spot/{period}/klines/{key}/15m/{key}-15m-{stamp}.zip'
        for attempt in range(2):
            try:
                with urllib.request.urlopen(url,timeout=12) as res, zipfile.ZipFile(io.BytesIO(res.read())) as z:
                    rows = csv.reader(io.StringIO(z.read(z.namelist()[0]).decode()))
                    for r in rows:
                        if r[0].isdigit():
                            data[coin][int(r[0])//1000000]=[float(r[1]),float(r[4])]
                break
            except Exception as e:
                print(key,stamp,str(e)[:80])
                time.sleep(1)
    print(coin,len(data[coin]))
out = Path('opening.json')
out.write_text(json.dumps(data,allow_nan=False,separators=(',',':')))
print(hashlib.sha256(out.read_bytes()).hexdigest())
if not all(data.values()):
    raise ValueError('missing source')
