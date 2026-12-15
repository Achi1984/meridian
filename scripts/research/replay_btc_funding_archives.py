"""Replay BTCUSDT Binance Vision monthly ZIPs; pass one or more archive globs per feed."""
import argparse
import csv
import glob
import json
from datetime import datetime, timezone
from io import TextIOWrapper
from zipfile import ZipFile

from btc_funding_carry import OKX_BTC_STEP, HOUR, PERIOD, replay


def load(patterns, funding=False):
    result = {}
    for pattern in patterns:
        files = sorted(glob.glob(pattern))
        if not files:
            raise ValueError("no archives for " + pattern)
        for path in files:
            with ZipFile(path) as archive, archive.open(archive.namelist()[0]) as raw:
                for row in csv.reader(TextIOWrapper(raw)):
                    if not row[0].isdigit():
                        continue
                    stamp = int(row[0])
                    if stamp >= 10**15:
                        stamp //= 1000
                    if funding:
                        if int(row[1]) != 8 or stamp % PERIOD >= 60_000:
                            raise ValueError("unexpected funding timestamp")
                        stamp -= stamp % PERIOD
                    elif stamp % HOUR:
                        continue
                    value = float(row[2 if funding else 1])
                    if stamp in result and result[stamp] != value:
                        raise ValueError("conflicting archive observations")
                    result[stamp] = value
    return result


def timestamp(day):
    return int(datetime.fromisoformat(day).replace(tzinfo=timezone.utc).timestamp()*1000)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("spot", "perp", "mark", "funding"):
        parser.add_argument("--" + key, required=True, nargs="+")
    parser.add_argument("--okx-lots", action="store_true", help="apply frozen OKX sizing as a sensitivity test")
    args = parser.parse_args()
    spot, perp, mark = (load(paths) for paths in (args.spot, args.perp, args.mark))
    rates = load(args.funding, True)
    for first, end in [("2025-01-08","2026-01-01"), ("2026-01-01","2026-11-01")]:
        start = timestamp(first)
        events = [(t,rates[t],mark[t],spot[t+HOUR],perp[t+HOUR])
                  for t in range(start-20*PERIOD,timestamp(end),PERIOD)]
        for mode in ("always","filtered"):
            for cost in (1,2):
                print(json.dumps(dict(start=first, endExclusive=end, mode=mode, costsMultiple=cost,
                                      okxLots=args.okx_lots, result=replay(events,start,mode,cost,step=OKX_BTC_STEP if args.okx_lots else None))))
