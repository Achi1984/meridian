"""Offline screening. No market data, order interface or 2027 input."""
from datetime import date
from fractions import Fraction
from pathlib import Path
import math
import json
import hashlib

CUTOFF = date(2026,11,30)
HERE = Path(__file__).parent


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def integer(x, minimum=1):
    require(type(x) is int and x>=minimum,'integer')
    return x


def num(x):
    require(type(x) in (float,int) and math.isfinite(x),'number')
    return x


def adjusted(ge, draws, trials):
    """Illustrative one-sided Monte Carlo p, conservative Bonferroni bound."""
    n=integer(draws)
    require(integer(ge,0)<=n,'invalid exceedance count')
    return min(Fraction(1),Fraction((ge+1)*integer(trials),n+1))


def screen(record):
    # Input is a synthetic review packet, never an authorization.
    require(record['kind']=='synthetic','no research ingestion')
    checks=['registry_complete','archive_reproduced','rights_verified','prior_plan',
            'identical_signals','costs_complete','risk_matched','power_justified',
            'independent_raw_replay','risk_reviewed']
    blockers=[k for k in checks if record.get(k) is not True]
    if not (record['author'].strip() and record['reviewer'].strip()
            and record['author'].strip().casefold()!=record['reviewer'].strip().casefold()):
        blockers.append('reviewer')
    periods=record['periods']
    require(isinstance(periods,list) and len(periods)>=2,'separate periods')
    n=integer(record['trials'])
    required=integer(record['minimum_independent_signals'])
    end=date.min
    count=0
    for i,period in enumerate(periods):
        start=date.fromisoformat(period['start'])
        finish=date.fromisoformat(period['end'])
        require(end<start<=finish<=CUTOFF,'time window')
        end=finish
        count+=integer(period['independent_signals'],0)
        require(set(period['cases'])=={'base','double'},'cost cases')
        for label,case in period['cases'].items():
            key=f'{i}/{label}'
            if integer(case['cost_multiplier'])!=(2 if label=='double' else 1):
                blockers.append(key+'/cost')
            net=num(case['net'])
            if net<=max(0,num(case['passive'])):
                blockers.append(key+'/net')
            if abs(net-num(case['replay']))>0.0100000001:
                blockers.append(key+'/replay')
            if adjusted(case['ge'],case['draws'],n)>Fraction(1,20):
                blockers.append(key+'/selection')
    if count<required:
        blockers.append('sample')
    return dict(status='BLOCKED' if blockers else 'SYNTHETIC_ONLY',
                reasons=blockers,authorized=False)


def historical(folder):
    """Parse only the two previously fixed audit reports. No historical run."""
    texts=[]
    for name in ('re134.txt','m19183.txt'):
        raw=(folder/name).read_bytes()
        expected=dict((line.split()[1],line.split()[0]) for line in
                      (HERE/'audit_inputs.sha256').read_text().splitlines())
        require(hashlib.sha256(raw).hexdigest()==expected[name],name)
        texts.append(raw.decode().splitlines())
    re_rows=[s.split() for s in texts[0] if s.split() and s.split()[0] in ('early','late')]
    rot=[s.split() for s in texts[1] if s.split() and s.split()[0] in ('early','OKX')]
    require(len(re_rows)==8 and len(rot)==4,'evidence coverage')
    wins=sum(float(x[4])>float(x[8]) for x in re_rows)
    negatives=[x[0]+'/'+x[1] for x in rot if float(x[4])<=0]
    return dict(authorized=False, winners=[], status='BLOCKED',
                RE134=dict(net_wins=wins, comparisons=len(re_rows)),
                M19183=dict(nonpositive=negatives, unchanged_candidate_only=True),
                unresolved=['global trial count','independent archive acceptance',
                            'predeclared power','forward evidence','economic full costs',
                            'independent risk acceptance'])


if __name__=='__main__':
    print(json.dumps(historical(HERE.parent/'audit-20261227'),indent=2))
