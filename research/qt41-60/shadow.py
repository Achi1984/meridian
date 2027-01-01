"""Portable offline sizing for additional account ledgers. No network or bot writes."""
import json
from pathlib import Path
import sys
import pandas as pd
from kelly import walk,ID


def evaluate(file):
    d=pd.read_csv(file)
    required=[ID,'entry','exit','net','unit','reference','trade_id']
    if (d.empty or d[required].isna().any().any() or d.duplicated([ID,'trade_id']).any()
            or d.reference.ne(1000).any() or d[ID].str.contains('M19.183',regex=False).any()):
        raise ValueError('provide reconciled, unique 1000-reference trades only')
    for name,g in d.groupby(ID):
        if g.unit.nunique()!=1:
            raise ValueError('mixed currency')
        p=walk(g)
        for x in p.itertuples():
            yield dict(strategy_id=name,entry=x.entry,exit=x.exit,prior=x.prior,unit=g.unit.iloc[0],
                       factor=None if pd.isna(x.quarter) else x.quarter,
                       scaled_net=None if pd.isna(x.scaled) else x.scaled,simulation_only=True)


if __name__=='__main__':
    print(json.dumps(list(evaluate(Path(sys.argv[1]))),allow_nan=False))
