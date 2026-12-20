"""Third paper arm on the same recorded tape: V2 + causal traded-volume gates.

This module never connects to an exchange or writes the source database.
The historical replay is labelled separately from the forward segment.
"""
import argparse
import json
import os
import sqlite3
import time
from pathlib import Path
from statistics import median
from math import isfinite

from engine import mid
from maker_depth import Depth, PairedMaker, size


def volume_gate(history, notional=None):
    """Use only the last 300 completed seconds. USDT turnover uses the book mid."""
    rows = list(history)[-300:]
    if len(rows) != 300 or any(b["ts"] != a["ts"]+1 for a,b in zip(rows,rows[1:])):
        return "volume_data", {}
    turnover = [(e["buy"]+e["sell"])*mid(e) for e in rows]
    if any(not isfinite(x) or x < 0 for x in turnover):
        return "volume_data", {}
    normal = median(sum(turnover[i:i+60]) for i in range(0,240,60))
    recent = sum(turnover[-60:])
    fast = sum(turnover[-10:])
    metrics = dict(recent60=recent, normal60=normal, recent10=fast,
                   relative60=recent/normal if normal > 0 else None,
                   orderNotional=notional, multiple10=fast/notional if notional else None)
    if normal <= 0 or recent < 0.75*normal:
        return "low_volume_60",metrics
    if notional is not None and (notional <= 0 or fast < 10*notional):
        return "low_volume_10",metrics
    return None,metrics


class VolumeDepth(Depth):
    def __init__(self):
        super().__init__()
        self.blocked_orders = self.blocked_fills = self.blocked_closed = 0
        self.blocked_base_pnl = 0.
        self.blocked_depth_closed = 0
        self.blocked_depth_pnl = 0.
        self.active_trim = self.forced_partial = 0
        self.block = self.last_block = self.last_closed_block = None
        self.blocked_cases = []
        self.reasons = {}
        self.last_metrics = None

    def _block(self, base, o, reason, phase, metrics):
        self.blocked_orders += 1
        self.skipped += 1
        self.reasons[reason] = self.reasons.get(reason,0)+1
        self.block = dict(ts=base.asof, symbol=o["symbol"], phase=phase, reason=reason, **metrics)
        self.last_block = dict(self.block)
        self.order = None

    def _exit(self,e):
        prior, pending = self.partial,self.pending
        result = super()._exit(e)
        if self.partial > prior:
            if pending == "trim":
                self.active_trim += 1
            else:
                self.forced_partial += 1
        return result

    def observe(self,base,events,new_order,new_fill,depth_new_fill=False):
        # PairedMaker already evaluated this completed tick. A resting limit
        # can only be cancelled AFTER an unfilled tick, never retroactively.
        if new_order:
            self.block = None
            o = base.order
            if o:
                h = list(base.hist[o["symbol"]])
                qty = size(o,h,self.cash)
                paused = self.paused if self.day == base.asof//86400 else self.cash <= 0
                eligible = not (self.pos or paused or base.asof-1 < self.cool or qty <= 0)
                if eligible:
                    reason,metrics = volume_gate(h[:-1])
                    phase = "signal"
                    if reason is None:
                        reason,metrics = volume_gate(h,o["price"]*qty)
                        phase = "submission"
                    self.last_metrics = dict(ts=base.asof,symbol=o["symbol"],**metrics)
                    if reason:
                        self._block(base,o,reason,phase,metrics)
                        new_order = False
        if new_fill and self.block:
            self.blocked_fills += 1
            self.blocked_cases.append(dict(self.block, fillTs=base.asof, baseCash=base.bot.cash,
                                     baseTrades=base.bot.trades, depthCash=base.depth_test.cash,
                                     depthTrades=base.depth_test.trades,
                                     depthFilled=depth_new_fill))
            self.block = None
        super().observe(base,events,new_order,new_fill)
        if self.order and not new_fill:
            o = self.order
            reason,metrics = volume_gate(base.hist[o["symbol"]],o["price"]*o["qty"])
            if reason:
                self._block(base,o,reason,"resting_limit",metrics)
        if not base.order:
            self.block = None
        for case in self.blocked_cases[:]:
            if "basePnl" not in case and base.bot.trades == case["baseTrades"]+1:
                base_pnl = base.bot.cash-case["baseCash"]
                self.blocked_base_pnl += base_pnl
                self.blocked_closed += 1
                case.update(basePnl=round(base_pnl,6),baseCloseTs=base.asof)
            if (case["depthFilled"] and "depthPnl" not in case
                    and base.depth_test.trades == case["depthTrades"]+1):
                depth_pnl = base.depth_test.cash-case["depthCash"]
                self.blocked_depth_closed += 1
                self.blocked_depth_pnl += depth_pnl
                case.update(depthPnl=round(depth_pnl,6),depthCloseTs=base.asof)
            if "basePnl" in case and (not case["depthFilled"] or "depthPnl" in case):
                self.last_closed_block = dict(case,closeTs=base.asof)
                self.blocked_cases.remove(case)

    def report(self,base):
        row = super().report(base)
        row.update(version=3,volBlockedOrders=self.blocked_orders,volBlockedFills=self.blocked_fills,
                   volBlockedClosed=self.blocked_closed,volBlockedBasePnl=round(self.blocked_base_pnl,6),
                   volBlockedDepthClosed=self.blocked_depth_closed,volBlockedDepthPnl=round(self.blocked_depth_pnl,6),
                   reasons=self.reasons,activeTrim=self.active_trim,forcedPartial=self.forced_partial,
                   spread=round(self.spread,6),slippage=round(self.slip,6),
                   funding=0 if not self.halted else None,lastMetrics=self.last_metrics,
                   lastBlock=self.last_block,lastClosedBlock=self.last_closed_block,
                   openBlockedCases=self.blocked_cases)
        return row


class VolumeMaker(PairedMaker):
    def __init__(self):
        super().__init__()
        self.volume = VolumeDepth()

    def observe(self,group):
        orders,filled,depth_filled = self.orders,self.filled,self.depth_test.filled
        super().observe(group)
        self.volume.observe(self,{e["symbol"]:e for e in group},
                            self.orders>orders,self.filled>filled,self.depth_test.filled>depth_filled)

    def summary(self):
        row = super().summary()
        row["volume"] = self.volume.report(self)
        row["baseRealized"] = round(self.bot.cash-1000,6)
        row["depth"].update(spread=round(self.depth_test.spread,6),
                            slippage=round(self.depth_test.slip,6))
        return row


def follow(path,start,output,once=False):
    """Incrementally consume committed ticks in bounded read-only transactions."""
    m = VolumeMaker()
    output = Path(output)
    with sqlite3.connect(Path(path).resolve().as_uri()+"?mode=ro",uri=True,timeout=2) as db:
        db.execute("PRAGMA query_only=ON")
        first = db.execute("SELECT ts FROM ticks WHERE ts=?",(start,)).fetchone()
        if not first:
            raise ValueError("first tick missing")
        historical = db.execute("SELECT max(ts) FROM ticks").fetchone()[0]
        cursor = start-1
        last_report = last_write = 0
        while True:
            rows = db.execute("SELECT ts,batch FROM ticks WHERE ts>? AND ts<=? ORDER BY ts",
                              (cursor,cursor+60)).fetchall()
            if not rows:
                nxt = db.execute("SELECT min(ts) FROM ticks WHERE ts>?",(cursor,)).fetchone()[0]
                if nxt is not None:
                    # No data in an entire minute: preserve the actual gap.
                    cursor = nxt-1
                    continue
            for ts,raw in rows:
                group = json.loads(raw)
                if any(e["ts"] != ts or not {"buyHigh","sellLow","bookMs","executionReady"} <= e.keys()
                       for e in group):
                    raise ValueError("incompatible tape")
                m.observe(group)
                if m.depth_test.halted:
                    raise ValueError("depth variant stopped")
                cursor = ts
            now = time.time()
            if m.asof is not None and (now-last_write >= 60 or
                    (m.asof >= historical and m.asof-last_report >= 60) or
                    (once and m.asof >= historical)):
                row = m.summary()
                row.update(mode="paper",historicalThrough=historical,reportedAt=int(now),
                           tapeLagSeconds=max(0,int(now)-m.asof))
                raw = json.dumps(row,allow_nan=False)
                temp = output.with_suffix(".tmp")
                temp.write_text(raw+"\n")
                temp.replace(output)
                if m.asof != last_report:
                    print(raw,flush=True)
                last_report = m.asof
                last_write = now
            if once and m.asof is not None and m.asof >= historical:
                return
            time.sleep(.15 if rows else 2)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("ledger")
    parser.add_argument("start",type=int)
    parser.add_argument("output")
    parser.add_argument("--once",action="store_true")
    args = parser.parse_args()
    os.nice(15)
    follow(args.ledger,args.start,args.output,args.once)
