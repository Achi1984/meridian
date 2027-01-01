"""Instrument map. No unsupported correlation or cross-account netting."""
from research import allocations,comparison
from pathlib import Path
import json
import pandas as pd


def exposures():
    joint=comparison()
    weights=json.loads(Path('mtlatest.json').read_text())['weights']
    if joint['mt']['corrected_net'] is not None:
        raise ValueError('review financing')
    # Only direct instrument overlap counts. Distinct instruments linked to gold
    # are shown together for economic interpretation, never for position netting.
    mapping={'SPY':'US equity','QQQ':'US listed growth','GLD':'gold ETF',
             'XAU':'gold','XAG':'silver','CL':'crude oil','EWY':'South Korea ETF',
             'BTC':'crypto','ETH':'crypto','SOL':'crypto','ALGO':'crypto'}
    history=allocations()
    result=[]
    for symbol,bucket in mapping.items():
        row=dict(symbol=symbol,bucket=bucket,MT_pct=100*weights.get(symbol,0),
                 ALGO120_market=symbol=='ALGO',RE134_market=symbol in ('SPY','QQQ','GLD','BTC'))
        if symbol in ('SPY','QQQ','GLD'):
            row.update(min_etf_sleeve_pct=history[symbol].min(),
                       max_etf_sleeve_pct=history[symbol].max())
        if symbol=='BTC':
            row.update(max_btc_target_usd=history.btc_usd_goal.max())
        row['direct_overlap']=symbol in weights and row['RE134_market']
        result.append(row)
    if set(weights)-set(mapping):
        raise ValueError('unknown MT instrument')
    return pd.DataFrame(result)


if __name__=='__main__':
    exposures().to_csv('overlap.csv',index=False,float_format='%.9g')
