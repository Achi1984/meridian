"""Synthetic-only ALGO receipts to isolated SQLite risk simulator. No orders."""
import sys
from pathlib import Path
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/x) for x in ('end190','end170')]
from relay import Relay
from safe import transact,need
def reserve(pair,pin,blob,receipt_pin,h,bar,now,ttl,marks):
    need(type(h)==int and h in (120,240) and type(bar)==int and type(now)==int
         and type(ttl)==int and ttl>0 and now<1796083200000,'synthetic scope')
    trace=Relay.replay(blob,receipt_pin).trace
    lag=trace.lag(h,bar)
    need(lag is not None and bar+lag[1]<=now<=bar+lag[0]+ttl,'missing, future or stale')
    # Fixed fictitious units. The economic event key is the bar, never the delivery clock.
    token=f'ALGO/{bar}/{h}'
    req=dict(token=token,account=str(h),coin='ALGO',event=bar,side=1,lots=1,unit=100,loss=5,fee=1)
    event=dict(token=token,message=token,ts=now,action='reserve',request=req)
    return transact(*pair,pin,event,marks,ttl)
