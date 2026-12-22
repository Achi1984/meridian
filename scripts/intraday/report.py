"""Reproducible, compact record. No network or execution interfaces."""
import csv
import hashlib
from pathlib import Path
import engine

DIGEST = '3bd27b91a8a8781e56eb64ca898c1b783d42ad2070ff520f06e41f1b70c79f99'


def compress(name, outfile, fields):
    with open(name,newline='') as source, open(outfile,'w',newline='') as out:
        writer = csv.writer(out,lineterminator='\n')
        writer.writerow(fields)
        for row in csv.DictReader(source):
            writer.writerow([round(float(row[k]),5) if row[k] and (k.endswith(('_bp','_pct')) or k in ('beta','p_holm','r')) else row[k]
                             for k in fields])


if __name__ == '__main__':
    if hashlib.sha256(Path('inputs.json').read_bytes()).hexdigest()!=DIGEST:
        raise ValueError('input differs from the frozen study')
    engine.main()
    compress('statistics.csv','lag.csv','half source target lag n r beta source_pct target_pct'.split())
    compress('trades.csv','screen.csv',('half source target lag rule active_days long_n short_n '
             'long_net_bp short_net_bp all_raw_bp all_net_bp all_stress_bp p_holm passes_both').split())
