"""Look up only exact observations missing in monthly files, plus short SOL funding intervals."""
from collect import archive
from datetime import datetime, timezone
import csv, json


with open('missing.csv') as f, open('patches.jsonl','w') as dst:
    for day,asset,kind in csv.reader(f):
        coin = asset+'USDT'
        wanted = {7500,72000,72300} if kind=='klines' else {0,7200,79200}
        values = {}
        for freq in ('1m','5m'):
            raw = archive(f'daily/{kind}/{coin}/{freq}/{coin}-{freq}-{day}')
            for row in csv.reader(raw):
                if not row or not row[0].isdigit():
                    continue
                stamp = int(row[0])//1000
                assert datetime.fromtimestamp(stamp,timezone.utc).date().isoformat()==day
                if stamp%86400 in wanted and (kind!='klines' or float(row[5])>0):
                    values.setdefault(stamp%86400,float(row[1]))
            if len(values)==len(wanted):
                break
        print(json.dumps([day,asset,kind,values],sort_keys=True),file=dst)
