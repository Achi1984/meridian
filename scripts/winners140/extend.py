"""Append research sections to a completed Winners report in a private staging directory."""
import json
from pathlib import Path
import activity
import filters
import legacy
import portfolio
import windows142


def extend(data, inputs, extras, observer, prior):
    now = data['as_of_ms']
    data['activity'] = activity.analyze(inputs['bundle'],data['accounts'],now)
    windows142.attach(data['activity'],extras.get('windows',{}))
    data['legacy'] = legacy.report(extras.get('legacy',{}),now)
    data['filters'] = filters.analyze(extras,observer,now)
    data['portfolio'] = portfolio.advance(prior,data['accounts']+data['legacy'],
                                          data['phase']['selected'],now)
    return data


def write(target):
    def read(path):
        return json.loads(Path(path).read_bytes())
    observer = Path('result/maker136.json')
    prior = Path('ledger/portfolio.json')
    if not prior.exists() and Path('ledger/report.json').exists() and 'portfolio' in read('ledger/report.json'):
        raise ValueError('missing previous portfolio')
    extra=read('extras.json')
    if Path('windows.json').exists():
        extra['windows']=read('windows.json')
    d=extend(read('result/report.json'),read('inputs.json'),extra,
             read(observer) if observer.exists() else None,read(prior) if prior.exists() else None)
    view = Path('result/Dashboard.md').read_text()
    intro, rest = view.split('## Marktphase',1)
    view='\n\n'.join([intro.rstrip(),portfolio.render(d['portfolio']),legacy.render(d['legacy']),
                        activity.render(d['activity']),filters.render(d['filters']),'## Marktphase'+rest])
    target.mkdir(exist_ok=True)
    (target/'Dashboard.md').write_text(view)
    for name,obj in [('report',d),('portfolio',d['portfolio'])]:
        (target/(name+'.json')).write_text(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n')


if __name__=='__main__':
    write(Path('expanded'))
