"""Instrument type metadata only. Never filter for active status."""
import json
from archive import fetch,rows
output = {}
for url in ['https://fapi.binance.com/fapi/v1/exchangeInfo','https://fapi.binance.com/fapi/v1/exchangeInfo?showPermissionSets=false']:
    try:
        data=json.loads(fetch(url))
        output = {r['symbol']:[r.get('underlyingType'),r.get('underlyingSubType'),r.get('contractType')]
                  for r in data['symbols'] if r['symbol'].endswith('USDT')}
        if output:
            break
    except Exception as exc:
        print(str(exc)[:65])
print(len(output))
print(rows('data/futures/um/monthly/klines/AMBUSDT/1d/AMBUSDT-1d-2025-03.zip')[:2])
with open('types.json','w') as f:
    json.dump(output,f)
