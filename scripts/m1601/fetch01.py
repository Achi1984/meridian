"""XAU/USD minute bars from HistData.com, combined into UTC hours (bid prices).

Usage: python fetch01.py OUT.csv.gz
"""
import http.cookiejar, io, re, sys, time, urllib.parse, urllib.request, zipfile
import pandas as pd

UA = {'User-Agent': 'Mozilla/5.0'}
PAGE = 'https://www.histdata.com/download-free-forex-historical-data/?/ascii/1-minute-bar-quotes/xauusd/'


def load(part):
    if part >= '2026/12': raise ValueError(part)
    for i in range(5):
        try:
            web = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
            url = PAGE + part.replace('/0', '/')
            page = web.open(urllib.request.Request(url, headers=UA), timeout=60).read().decode('utf8', 'replace')
            f = dict(re.findall(r'<input[^>]*name="(\w+)"[^>]*value="([^"]*)"', page))
            body = urllib.parse.urlencode({k: f[k] for k in ('tk', 'date', 'datemonth', 'platform', 'timeframe', 'fxpair')}).encode()
            raw = web.open(urllib.request.Request('https://www.histdata.com/get.php', data=body, headers={**UA, 'Referer': url}), timeout=180).read()
            z = zipfile.ZipFile(io.BytesIO(raw)); name = next(n for n in z.namelist() if n.endswith('.csv'))
            x = pd.read_csv(z.open(name), sep=';', header=None, names=['t', 'o', 'h', 'l', 'c', 'v'])
            x['t'] = pd.to_datetime(x.t, format='%Y%m%d %H%M%S') + pd.Timedelta(hours=5)      # file time is UTC-5 all year
            return x.set_index('t')
        except (OSError, KeyError, zipfile.BadZipFile): time.sleep(5 + 10 * i)
    raise RuntimeError(part)


if __name__ == '__main__':
    parts = [str(y) for y in range(2009, 2026)] + [f'2026/{m:02d}' for m in range(1, 12)]
    out = []
    for p in parts:
        x = load(p).sort_index(); x = x[~x.index.duplicated()]
        out.append(x.resample('1h').agg(dict(o='first', h='max', l='min', c='last')).dropna())
        print(p, len(x), len(out[-1]), flush=True); time.sleep(1)
    x = pd.concat(out)
    # Checked against cubrik: labels run one hour late while Europe is on summer time.
    # Closed hours at the change keep the shift free of overlaps.
    summer = x.index.tz_localize('UTC').tz_convert('Europe/London').map(lambda t: bool(t.dst())).to_numpy(bool)
    x.index = x.index - pd.to_timedelta(summer.astype(int), unit='h')
    x = x.groupby(level=0).agg(dict(o='first', h='max', l='min', c='last'))
    x.round(3).to_csv(sys.argv[1]); print(len(x), x.index.min(), x.index.max())
