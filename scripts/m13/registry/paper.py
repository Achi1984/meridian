"""Private offline snapshot. No API, writes only to stdout."""
import csv
from datetime import datetime, timezone
import json
import sys


def stamp(ms):
    dt = datetime.fromtimestamp(ms/1000,timezone.utc)
    if dt.year>=2027:
        raise ValueError('reserved')
    return dt.strftime('%Y-%m-%d %H:%M:%S')


def export(report, out):
    accounts = report['accounts']+report['legacy']
    if len(set(a['branch'] for a in accounts))!=len(accounts):
        raise ValueError('duplicate account')
    fields = 'initial_usdt closed open realized_net_usdt total_net_usdt return_pct reported_cost_usdt reported_funding_usdt stress_total_usdt max_drawdown_pct blocked missed'.split()
    out.writerow(['Bericht UTC','Stand UTC','Gruppe','Konto','Version','Start USDT','Zu','Offen','Realisiert USDT','Netto inkl. offen USDT','Netto %','Kosten USDT','Funding USDT','Stress USDT','Max. Rückgang %','Blockiert','Verpasst','Hinweise','Quellversion'])
    for a in accounts:
        if a.get('equity_usdt') is not None and abs(a['equity_usdt']-a['initial_usdt']-a['total_net_usdt'])>1e-5:
            raise ValueError(a['branch'])
        if 'funding_gaps' in a['warnings'] and a['total_net_usdt'] is not None:
            raise ValueError('ambiguous net')
        def value(k):
            v = a.get(k)
            return f'{v:.4f}'.replace('.',',') if isinstance(v,float) else v
        out.writerow([stamp(report['as_of_ms']),stamp(a['observed_ms']),a['role'],a['branch'],a.get('version'),
                      *map(value,fields),', '.join(a['warnings']),a.get('source_blob_sha')])


if __name__=='__main__':
    with open(sys.argv[1]) as f:
        print('\ufeff',end='')
        export(json.load(f),csv.writer(sys.stdout,delimiter=';'))
