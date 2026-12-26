"""Offline-only dual contraction flag. Profit condition handled by the caller."""
import json
import math
from pathlib import Path

from history import guard, M
from oi135 import amounts, day

CHECKS = (60,120,180)


def flag(t,k,oi,volumes):
    if k not in CHECKS:
        raise ValueError('unsupported checkpoint')
    end = t+k*M
    guard(end)
    old,new = oi.get(end-35*M),oi.get(end-5*M)
    window = [volumes.get(ts) for ts in range(end-60*M,end,M)]
    if not all(type(v) in (float,int) and 0<v<math.inf for v in (old,new)):
        return None
    if not all(type(v) in (float,int) and 0<=v<math.inf for v in window):
        return None
    return new<old and math.fsum(window[30:])<math.fsum(window[:30])


def protections(root,longs):
    guard()
    root = Path(root)
    times = [r[0]-5*M for r in longs]
    if len(set(times))!=len(times) or any(type(t) is not int or t<0 or t%(15*M) for t in times):
        raise ValueError('signal grid')
    for t in times:
        guard(t+max(CHECKS)*M)
    required = {day(t+(k-d)*M) for t in times for k in CHECKS for d in (35,5)}
    oi = amounts(root/'m194ctx',required)
    result = {}
    for t in times:
        guard(t+max(CHECKS)*M)
        path = root/'m195'/'paths'/f'{t}.json'
        volumes = {}
        if path.exists():
            for row in json.loads(path.read_bytes()):
                ts = row['time']
                guard(ts)
                if ts>=t+max(CHECKS)*M:
                    continue
                if type(ts) is not int or ts<t or ts%M or ts in volumes:
                    raise ValueError('invalid minute grid')
                volumes[ts] = row.get('volume')
        for k in CHECKS:
            result[t,k] = flag(t,k,oi,volumes)
    return result
