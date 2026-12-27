"""Count documented screening configurations, no new trading calculation."""
import csv
import hashlib
import io
import sys
from pathlib import Path

PINS = """
4c35c4a9db258dbad559bf255546574a7fa079b9974b3adaafaf7ecdbbd63506  m13/registry/registry.csv
446b6931b20b91b9a3279fb0f5e3de62728084958f91a577b0fd3fe67dfcc5a9  m13/registry/repeats.csv
22ec457ebe34fb9d3c4342ffec820ed1f1d249cbfb2f2d05ac99585886d9b902  m1415/results.csv
a64c1c2db61a66462c6652fc186f48ac23188d483d728e531ea6746911390642  m1495/summary.csv
3c73dab403c54de2d44f6638a81e32941e3ae71c8cb2bd9831c0451b2d514572  m1580/summary.csv
e566049ca5b26747797a0db44dc2b1edfe4e896ec7589bfb467d50f1feea747f  m1590/summary.csv
aeb3284017c2889eefa0729ff313dd81bff1c1630b6f669db977a809c482ae58  m17/research2531/trials.csv
f4bf0eebc778d6c98baafd2ea4e7730e2138af216c943b0682f8d15c83e62600  m19100/scores185.csv
"""
A = "a4514795556c46d5a099ffcf7d42b8da20b4a4df"
B = "70431e0c9dc2d442a33d11421023dfa6403e46aa"
C = "76be224287752ed6dc916646055039dbab9f281a"


def build(root):
    found = {}
    for entry in PINS.strip().splitlines():
        digest, name = entry.split()
        branch = name.split('/')[0]
        commit = {'m17': B, 'm19100': C}.get(branch, A)
        raw = (root / name).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError(name)
        for i, row in enumerate(csv.DictReader(io.StringIO(raw.decode())),1):
            status = 'documented'
            if branch == 'm13':
                if 'original' in row and not row['id'].startswith('paired-90-down-'):
                    continue
                key = 'M13/'+row['id']
                if 'original' in row:
                    status = 'same_sample_distinct_definition'
                else:
                    status = 'local_candidate' if row['candidate']=='True' else 'not_selected'
            elif branch == 'm1415':
                if (row['period'],row['market']) != ('2025','all'):
                    continue
                key = 'M14.11-15/'+row['rule']
            elif branch == 'm1495':
                key = 'M14.91-95/'+row['rule']
                status = 'target_failed' if row['target']=='False' else 'check'
            elif branch in ('m1580','m1590'):
                key = 'M15/'+row['rule']
                if key in found:
                    if key not in ('M15/M15.70','M15/M15.77') or found[key][-1]!=row['net']:
                        raise ValueError(key)
                    continue
            elif branch == 'm17':
                key = 'M17/'+row['market']+'/'+row['rule']
                status = row['verdict']
            elif branch == 'm19100':
                if (row['period'],row['bp']) != ('2024-26','7'):
                    continue
                key = 'M19/'+row['mode']+'/limited='+row['limited']
            else:
                raise ValueError(branch)
            if key in found or int(row['n']) < 1:
                raise ValueError(key)
            found[key] = (key,commit,'scripts/'+name,i,status,row['n'],
                          'mean_net' if branch=='m17' else 'net',
                          '' if branch=='m19100' else row.get('net',row.get('mean_net')))
    if len(found)!=136 or 'M19/183/limited=False' not in found:
        raise ValueError('incomplete evidence')
    return found.values()


if __name__ == '__main__':
    rows = build(Path(sys.argv[1]))
    out = csv.writer(sys.stdout,lineterminator='\n')
    out.writerow(['selection_key','commit','file','data_row','source_status','n','metric','source_value'])
    out.writerows(rows)
