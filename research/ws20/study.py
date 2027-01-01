"""Run WS06–10 for the same development archive. No network without --fred."""
import argparse
import os
from pathlib import Path
import pandas as pd
from research.ws20 import replay, portfolio, macro


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--vintages", type=Path)
    source.add_argument("--fred", action="store_true")
    args = parser.parse_args()
    base, _ = replay.reconstruct(args.folder, 1)
    dates = base.index
    data = (pd.read_csv(args.vintages) if args.vintages else
            macro.download(dates[0],dates[-1],os.environ["FRED_API_KEY"]))
    score = macro.scores(data, dates).score
    for name in base:
        print(name, macro.diagnostics(score,base[name]).to_string(index=False))
    for factor in (1,2):
        panel, _ = replay.reconstruct(args.folder,factor)
        table, _, status = portfolio.compare(panel,data)
        print(status.value_counts(), table[table.bp==10*factor].to_string(index=False))


if __name__ == "__main__":
    main()
