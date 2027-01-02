"""Run against the reviewed offline references from the agent PRs."""
from importlib.util import spec_from_file_location, module_from_spec
from pathlib import Path
from unittest.mock import patch
import csv
import sys
import study


def copilot(path):
    spec = spec_from_file_location('copilot',path)
    ref = module_from_spec(spec)
    spec.loader.exec_module(ref)
    with patch('study.adjusted',wraps=study.adjusted) as tests, patch('study.ranking',wraps=study.ranking) as ranks:
        study.report(*study.study(study.read()))
    if (tests.call_count,ranks.call_count)!=(60,2):
        raise ValueError('incomplete')
    for call in tests.call_args_list:
        if ref.adjusted(*call.args)!=study.adjusted(*call.args):
            raise ValueError('p60')
    for call in ranks.call_args_list:
        if ref.ranking(*call.args)!=study.ranking(*call.args):
            raise ValueError('rank')
    print('60 block tests and both ranking windows match')



def claude(folder):
    expected = {(str(r['year']),r['basket'],bp): r for r in study.study(study.read())[1]
                for bp in ('7','21')}
    for name,metric,field in [('netto','net','net'),('drawdown','dd','weekly_dd')]:
        with (folder/(name+'.csv')).open() as f:
            remaining = expected.copy()
            for r in csv.DictReader(f):
                key = (r['year'],r['portfolio'].replace('ALGO120','ALGO'),r['bp'])
                value = remaining.pop(key)['fixed_'+r['bp']+'_'+metric]
                normalized = round(value+1000,4) if metric=='net' else round(-value/100,6)
                if normalized!=float(r[field]):
                    raise ValueError((key,field))
            if remaining:
                raise ValueError('incomplete')
    print('60 NAVs and 60 drawdowns match at source precision')


if __name__ == '__main__':
    copilot(Path(sys.argv[1]))
    claude(Path(sys.argv[2]))
