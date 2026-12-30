"""Read-only, pinned inventory. No script from a data branch is executed."""
from __future__ import annotations

import argparse
import csv
import json
from hashlib import sha256
import math
import re
import subprocess
from zipfile import ZipFile
from collections import Counter
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

MAIN = "2c63df5d8f01330824ffa62b78c47f94be89cf96"
PAPER = "bb7e6796032b8518ccc7fa0f5462fa855d70a76e"
DAY = "2026-12-30"
LIMIT = "2027-03-31"
ROOT = Path(__file__).resolve().parents[2]
REPORT = ROOT / "research/paper-inventory-2026-12-30"
UNDECIDED = "UNENTSCHIEDEN"

# Types refer to the workflow as a whole. A research job can contain multiple shadow accounts.
GROUPS = {
    "Wächter": "btc-entry-dashboard-audit asset-watch-mirror-watchdog claude-watchdog-15m meridian-observation-health northflank-health runtime-smoke strategy-cadence-audit",
    "Datensammler": "asset-watch-mirror mr-events mr-observe spot-discovery solana-scanner-live market126 eth-usdc-next-block launch-liquidity-paper solana-graduated-paper",
    "Dashboard": "meridian-exit-monitor solana-graduated-results solana-af-dashboard solana-paper-dashboard top100-dashboard meridian-snapshot recover-bot-starts reversal-board",
    "CI": "copilot-ci-event-pilot copilot-coding-pilot",
    "Geschützt": "d2-okx-demo forward-tracker v4-stage-b",
    "Forschung": "solana-buyer-impact btc-range-trap forward-lab lab170 lab175 night-lab phase-lab v1230-hunter volume-replay",
    "Gemischt": "v12-research lab150 lab155 winners140 short-radar top100-runner-paper volume176",
    "Demo": "okx-fib-demo okx-short-filter okx-swing-demo",
}
KIND = {name: key for key, names in GROUPS.items() for name in names.split()}


def stamp(value):
    if value is None:
        return None
    if isinstance(value, str):
        x = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if x.tzinfo is None:
            x = x.replace(tzinfo=timezone.utc)
    else:
        x = datetime.fromtimestamp(value / (1000 if value > 1e11 else 1), timezone.utc)
    return x.astimezone(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def number(x):
    if x is None:
        return None
    if isinstance(x, bool) or not math.isfinite(float(x)):
        raise ValueError(f"invalid numeric value: {x}")
    return float(x)


def metrics(trades, pnl="net", at="exit_time"):
    """Use the realized PnL of the whole ledger. Never trim a loss when removing winners."""
    events = [(stamp(x.get(at)), number(x[pnl])) for x in trades]
    if any(v is None for _, v in events):
        raise ValueError("unpriced trade")
    times = [d for d, _ in events if d]
    gains = sorted([v for _, v in events if v > 0], reverse=True)
    losses = [-v for _, v in events if v < 0]
    net = math.fsum(v for _, v in events)
    return dict(count=len(events), realized=net,
                profit_factor=math.fsum(gains) / math.fsum(losses) if losses else None,
                ex_top3=net - math.fsum(gains[:3]), last=max(times) if times and len(times)==len(events) else None)


def judge(n, net, pf, ex3, annual=None):
    if annual is not None and annual < 0:
        return "STOPPEN"
    if n is not None and n >= 30:
        if (net is not None and net < 0) or (pf is not None and pf < 1):
            return "STOPPEN"
        if net is not None and net > 0 and ex3 is not None and ex3 > 0:
            return "BEHALTEN"
    return UNDECIDED


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, list(rows[0]), lineterminator="\n")
        writer.writeheader()
        for row in rows:
            writer.writerow({k: round(v, 10) if isinstance(v, float) else v for k,v in row.items()})


def review_time(latest, activity, empty_since, through, gaps=False):
    """Keep the age of a trade independent of the quality of its cost estimate."""
    activity = stamp(activity)
    if activity and (activity[:10] > DAY or (through and activity > through)):
        raise ValueError("activity outside data window")
    if activity and (not latest or activity > latest):
        anchor, basis = activity, "Einstieg oder Ausführung"
    elif latest:
        anchor, basis = latest, "Abschluss"
    elif empty_since:
        anchor, basis = empty_since, "Start"
    else:
        return None, None, None, None
    deadline = datetime.fromisoformat(anchor.replace("Z", "+00:00")) + timedelta(days=30)
    due = deadline.date().isoformat()
    action = None
    if due <= DAY:
        covered = through and datetime.fromisoformat(through.replace("Z", "+00:00")) >= deadline
        action = "30 Tage – Owner" if covered and not gaps else "30 Tage – Beleg prüfen"
    return anchor, basis, due, action


class Inventory:
    def __init__(self, main, paper, cache):
        self.paper, self.cache, self.main = paper, cache, main
        for line in (REPORT / "input-sha256.txt").read_text().splitlines():
            digest, name = line.split("  ", 1)
            prefix, relative = name.split("/",1)
            path = {"main":main, "paper":paper, "audit":REPORT}[prefix] / relative
            if sha256(path.read_bytes()).hexdigest() != digest:
                raise ValueError(f"source differs from pinned inventory: {name}")
        self.refs = dict(line.split() for line in (REPORT / "refs.txt").read_text().splitlines())
        self.variants = []
        self.workflows = {}
        for file, state, run, date, conclusion in json.loads((REPORT / "runs.json").read_text()):
            name = Path(file).stem
            src = (main / ".github/workflows" / file).read_text()
            crons = re.findall(r"^\s*-\s*cron:\s*['\"]([^'\"]+)['\"]", src, re.M)
            if not crons and "workflow_run:" not in src:
                raise ValueError(f"unexpected trigger: {name}")
            trigger = "; ".join(crons)
            chained = re.search(r"^\s*workflows:\s*\[([^\]]+)\]", src, re.M)
            if "workflow_run:" in src:
                trigger += (" + " if trigger else "") + "workflow_run: " + chained.group(1).replace("'", "").replace('"', "")
            self.workflows[name] = dict(workflow=file, group=KIND.get(name, "Paper / Vorwärts"),
                state=state, trigger=trigger, cron=bool(crons),
                run_id=run, run_utc=date, run_status=conclusion)
        scheduled = {p.stem for p in (main / ".github/workflows").glob("*.y*ml")
                     if re.search(r"^\s*(schedule|workflow_run):", p.read_text(), re.M)}
        if scheduled - self.workflows.keys():
            raise ValueError(("Missing schedule", sorted(scheduled - self.workflows.keys())))

    def branch(self, ref, file="state.json"):
        return json.loads(subprocess.check_output(
            ["git", "-C", str(self.cache), "show", f"{self.refs[ref]}:{file}"]))

    def events(self, ref):
        rev = self.refs[ref]
        files = subprocess.check_output(
            ["git", "-C", str(self.cache), "ls-tree", "--name-only", f"{rev}:events"], text=True)
        return [e for p in files.splitlines() if p.endswith(".json") for e in self.branch(ref, "events/"+p)]

    def get(self, name):
        return json.loads((self.paper / (name+".json")).read_text())

    def row(self, workflow, variant, source, start=None, through=None, *, trades=None, pnl="net",
            at="exit_time", closed=None, realized=None, total=None, dd=None, dd_cash=None, cost="",
            currency="USDT", backtest="", note="", complete=False, cutoff=None, proxy=None,
            annual=None, archive=False, protected=False, kind="Konto", latest=None, activity=None,
            gaps=False, empty_evidence=False):
        job = self.workflows[workflow]
        is_off = job["state"] == "disabled_manually" or archive
        key = workflow, variant
        if key in {(Path(x["workflow"]).stem, x["variant"]) for x in self.variants}:
            raise ValueError(f"duplicate {key}")
        proof = "Ausgenommen" if protected else ("Aggregat" if closed is not None or total is not None else "Daten fehlen")
        pf = ex3 = None
        if trades is not None:
            m = metrics(trades, pnl, at)
            mismatch = ((closed is not None and closed != m["count"]) or
                (realized is not None and not math.isclose(number(realized), m["realized"], abs_tol=0.000001)))
            if mismatch:
                complete = False
                proof = "Journal weicht ab"
                note += f" Journal n={m['count']}, Summe {m['realized']:.6f}. Keine Kennzahlen aus Teilmenge."
            else:
                proof = "Einzelsumme"
                closed, realized, pf, ex3 = m["count"], m["realized"], m["profit_factor"], m["ex_top3"]
                latest = latest or m["last"]
        realized, total = number(realized), number(total)
        start, through, latest = map(stamp, (start, through, latest))
        if any(t and t[:10] > DAY for t in (start, through, latest)):
            raise ValueError("outside inventory date "+variant)
        verdict = judge(closed, realized, pf, ex3, annual) if complete else UNDECIDED
        action = "Prüfen"
        end = min((stamp(cutoff) or LIMIT)[:10], LIMIT)
        empty = start if closed == 0 and (complete or empty_evidence) else None
        anchor, basis, review, due_action = review_time(latest, activity, empty, through, gaps)
        if protected:
            verdict, action, review, end = "GESCHÜTZT", "Nicht anfassen", None, None
            anchor = basis = None
        elif is_off:
            action, review, end = "Nur archivieren", None, None
            anchor = basis = None
        elif verdict == "STOPPEN":
            action, end = "Zum Stopp vorlegen", None
        elif due_action:
            action = due_action
        elif verdict == "BEHALTEN":
            action, end = "Behalten", None
        elif proxy is not None and proxy < 0:
            action = "Grenzfall Jahrestest – Owner"
        elif not complete:
            action = "Beleg prüfen"
        elif end <= DAY:
            action = "Termin erreicht – Owner"
        # Do not present figures lacking funding as all-in net PnL.
        provisional = "vor funding" in cost.lower()
        partial = (realized if realized is not None else total) if provisional else None
        if provisional:
            realized = total = pf = ex3 = None
        if not source.startswith(("v12-", "mr-paper-", "artifact:", "main:", "external:")):
            source = "paper-dashboard-data:"+source
        strategy = f"{workflow}/{variant}"
        if annual is not None and workflow == "btc-entry-forward":
            strategy = f"btc-entry-forward/{variant.split('/')[-1]}"
        if variant.startswith("btc-direction-forward/"):
            job = self.workflows["btc-direction-forward"]
        self.variants.append(dict(**job, variant=variant, strategy_id=strategy, type=kind, source=source,
            start_utc=start, data_utc=through, last_close_utc=latest, closed=closed,
            unit=currency, net_closed=realized, net_incl_open=total, pre_funding_only=partial, profit_factor=pf,
            ex_top3=ex3, max_dd_pct=number(dd), max_dd_amount=number(dd_cash), costs=cost,
            evidence=proof, usable=complete, backtest=backtest or "kein Variantenbeleg",
            proxy_365_net=proxy, annual_365_net=annual, verdict=verdict,
            action=action, review_30d=review, end_date=end, note=note.strip(),
            review_anchor_utc=anchor, review_basis=basis))

    def save(self, output):
        output.mkdir(parents=True, exist_ok=True)
        counts = Counter(v["workflow"] for v in self.variants)
        jobs = [dict(**j, variants=counts[j["workflow"]],
                     definition=f"main:.github/workflows/{j['workflow']}") for j in self.workflows.values()]
        write_csv(output / "workflows.csv", sorted(jobs,key=lambda r:r["workflow"]))
        write_csv(output / "variants.csv", sorted(self.variants, key=lambda r:(r["workflow"],r["variant"])))
        print(len(jobs), Counter(j["state"] for j in jobs), len(self.variants), Counter(v["action"] for v in self.variants))
        print("No variants:", [j["workflow"] for j in jobs if not j["variants"] and
              j["group"] in ("Paper / Vorwärts", "Gemischt", "Demo", "Geschützt")])


def historical(path):
    """Reconcile the archived prospective comparison. Use the actual 4-bar holding rule."""
    if sha256(path.read_bytes()).hexdigest() != "8cb10ae2a6bc94e91d17d3ad806d2d25ad5345491891fe3923a401f3dfedc947":
        raise ValueError("unrecognized historical archive")
    rows = {}
    with ZipFile(path) as archive:
        report = json.loads(archive.read("report.json"))
        for file in sorted(set(archive.namelist()) - {"report.json","btc.json"}):
            source = json.loads(archive.read(file))
            for t in source["rows"]:
                key = (t["idea"], t["reverse"], t["delay"] * 15)
                end = source["bars"][t["i"] + t["delay"] + 4]["time"]
                if end > report["cutoff"]:
                    raise ValueError("invalid forward trade")
                rows.setdefault(key, []).append(dict(net=t["net"],exit_time=end))
    if len(rows) != len(report["summary"]) or report["missing"]:
        raise ValueError("incomplete archive")
    for arm in report["summary"]:
        key = (arm["idea"], arm["reverse"], arm["minutes"])
        m = metrics(rows[key])
        if m["count"] != arm["n"] or not math.isclose(m["realized"],arm["net"],abs_tol=1e-8):
            raise ValueError("archived totals mismatch")
        arm.update(profit_factor=m["profit_factor"],ex_top3=m["ex_top3"],last=m["last"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--main", type=Path, default=ROOT)
    parser.add_argument("--paper", type=Path, required=True)
    parser.add_argument("--cache", type=Path, required=True, help="Local Git object store for refs.txt")
    parser.add_argument("--out", type=Path, default=REPORT)
    parser.add_argument("--prospective", type=Path, help="Verify summary against archived 26 Dec ZIP")
    args = parser.parse_args()
    if args.prospective:
        if historical(args.prospective) != json.loads((REPORT/"forward-20261226.json").read_text()):
            raise ValueError("historical record mismatch")
    inv = Inventory(args.main, args.paper, args.cache)
    v12(inv)
    runner(inv)
    bitcoin(inv)
    other(inv)
    inv.save(args.out)


V12_COST = "OKX 7 bp/Seite pauschal + Funding"
MAKER = "Maker-Modell 2 bp Einstieg, 7 bp Ausstieg + Funding"
VOL_COST = "5 bp Gebühr + 3 bp Slippage/Seite + Funding"


def v12(inv):
    board = inv.branch("v12-reversal-board", "history.json")
    algo = inv.branch("v12-lab155", "year.json")["windows"]["365"]
    long_short = inv.branch("v12-lab160", "report.json")["windows"]["365"]
    for name in sorted(board):
        ref = "v12-" + name
        state = inv.branch(ref)
        events = [e for e in inv.events(ref) if e["action"] == "exit"]
        coin = name.split("-")[0].upper()
        source = ref + ":state.json + events/*.json"
        backtest, proxy = "", None
        if name == "algo-240":
            proxy = algo["2.0"]["fixed"]["net"]
            backtest = "V12.151 ALGO 2% 240m, Binance statt OKX, v12-lab155:year.json 365/2.0/fixed"
        elif coin in long_short["long"]:
            bt = long_short["long"][coin]["fixed"]
            backtest = f"Nur Familie V12.156 1,5% 240m {bt['net']:.2f} USDT, andere Schwelle bzw. Dauer"
        history = board[name]
        same = (state["closed"] == history["closed"] and math.isclose(state["equity"], history["equity"]))
        inv.row(name, state["version"], source, state["start"], state["observed_until"],
                trades=events, closed=state["closed"], realized=state["net"] if not state["position"] else None,
                total=state["equity"]-state["initial"], dd=history["worst"] if same else None,
                cost=V12_COST, backtest=backtest, proxy=proxy, complete=True,
                note="Beobachteter DD v12-reversal-board:history.json." if same else "Board zeitversetzt.")
        for axis in ("shadow", "alternatives", "paired"):
            for arm in sorted({k for e in events for k in (e.get(axis) or {})}):
                subset = [e[axis][arm] for e in events if arm in (e.get(axis) or {})]
                inv.row(name, f"{axis}/{arm}", source, state["start"], state["observed_until"],
                        trades=subset, kind="Gepaarter Vergleich", cost=V12_COST,
                        complete=len(events) == len(subset), note="Konditionale Vergleichstrades, kein eigenes Kapital.")
    for name in ("portfolio-5000","corr-5000","maker108","phase-bull","phase-switch","young-fixed","young-adaptive"):
        ref = "v12-" + name
        source = ref + ":state.json + events/*.json"
        state = inv.branch(ref)
        job = {"young":"young120", "phase":"phase132"}.get(name.split("-")[0], name)
        events = inv.events(ref)
        for arm, account in [(name,state), *state.get("comparisons",{}).items()]:
            ledger = (events if arm == name else [e for item in events if item.get("mode")==arm for e in item["events"]])
            exits = [e for e in ledger if e["action"]=="exit"]
            inv.row(job, arm, source, state["start"], state["observed_until"], trades=exits,
                    activity=max((p["at"] for p in account["positions"].values()), default=None) if name=="maker108" else None,
                    gaps=bool(state.get("missed")),
                    closed=account["closed"], realized=account.get("realized"),
                    total=account["equity"] - account["initial"], dd=account["max_dd"],
                    at="at" if name=="maker108" else "exit_time",
                    cost=MAKER if state.get("mode")=="maker" else "Pauschalkosten + Funding",
                    complete=True, note=f"{state['version']}, {len(account['positions'])} offen, "
                                        f"{state.get('missed','–')} verpasste Beobachtungen.")
    for ref in sorted(k for k in inv.refs if k.startswith("mr-paper-")):
        d=inv.branch(ref)
        inv.row("mr-paper", d["bot"], ref+":state.json", d["start"], d["last"],
                trades=d["closed"], at="exit", total=d["equity"]-d["initial"], dd=d["max_dd"]*100,
                complete=True, cost="Modellkosten + Funding")
    v = inv.branch("v12-volume176")
    oi = inv.branch("v12-lab180","annual.json")["windows"]["365"]["oi"]
    if not math.isclose(oi["gross"] + oi["funding"] - oi["cost"], oi["net"]):
        raise ValueError("V12.177 annual OI arithmetic mismatch")
    for arm, title in (("volume","V12.176"),("cascade","V12.180")):
        totals = v["totals"][arm]
        inv.row("volume176", title, "v12-volume176:state.json#"+arm, v[arm]["created"], v["updated"],
                trades=v[arm]["journal"], at="marked", closed=totals["closed"], realized=totals["realized"],
                total=totals["net"], cost=VOL_COST, complete=True,
                backtest="V12.177 BTC/ETH/SOL 210 Abschlüsse, Binance statt OKX, andere Ausführung, v12-lab180:annual.json 365/oi" if arm=="volume" else "",
                proxy=oi["net"] if arm=="volume" else None, note="Gemeinsamer Workflow mit eigener Kaskadenstudie.")
    maker = inv.branch("v12-winners140","maker136.json")["engine"]
    inv.row("winners140","V12.136", "v12-winners140:maker136.json#engine",
            maker["start"], maker["observed_until"], closed=maker["closed"], realized=maker["realized"],
            activity=max((p["at"] for p in maker["positions"].values()), default=None), gaps=bool(maker["missed"]),
            total=maker["net"], dd=maker["max_dd"], cost=MAKER, kind="Schatten",
            complete=not maker["live"], note="Kontoaggregat, keine Exitreihe. rows enthält nur blockierte Signale.")
    port = inv.branch("v12-winners140","portfolio.json")
    inv.row("winners140",port["version"],"v12-winners140:portfolio.json",port["start"],port["last"],
            total=port["net"], dd=port["max_dd"], note="Gewichtete Nachbildung, keine Einzeltrades.")
    history = inv.branch("v12-data","output/trades.json")
    for file in ("output/forward.json","output/challengers.json","maker-output/forward.json"):
        maker = file.startswith("maker-")
        ref = "v12-maker-data" if maker else "v12-data"
        data = inv.branch(ref,file)
        for variant, acct in data["accounts"].items():
            hist=history.get("holdout-"+variant)
            a=acct.get("summary",acct)
            inv.row("maker-study" if maker else "v12-research", variant, ref+":"+file, data["start"],
                    data.get("until",data.get("end")), trades=acct["trades"], closed=a["trades"] if maker else None,
                    total=a["net"] if maker else a["equity"]-1000, dd=a["drawdown"]*100,
                    cost="Maker + Fundingmodell" if maker or "maker_fee_bps" in a else "5 bp Gebühr + 2 bp Slippage/Seite + Funding",
                    backtest=f"v12-data:output/trades.json holdout-{variant} Equity {hist['equity']:.2f}" if hist else "",
                    complete=a.get("status")=="ok" or maker, note=str(a["status"]))
    # Forward sweeps are separated from the account balances. Never pool overlapping variants.
    lab = inv.branch("v12-lab150","report.json")
    for family, accounts in lab["forward"].items():
        for label, acc in accounts.items():
            coin, param = label.split("/")
            test = lab["history"][family][label]
            history_note = f"v12-lab150:report.json history {test['net']:.2f} USDT"
            proxy = None
            if family == "reversal" and coin == "ALGO" and param != "adaptive":
                proxy = algo[str(float(param))]["fixed"]["net"]
                history_note += ", V12.151 365d Binance statt OKX"
            elif family == "reversal" and coin in long_short["long"] and param in ("1.5","adaptive"):
                proxy = long_short["long"][coin]["fixed" if param=="1.5" else "adaptive"]["net"]
                history_note += ", V12.156 365d Binance statt OKX"
            elif family=="short" and coin in long_short["short"]:
                proxy=long_short["short"][coin][param]["net"]
                history_note += ", v12-lab160:report.json 365d Binance statt OKX"
            part = family=="reversal"
            journal = acc["recent"] if part else [t for t in acc["trades"] if t["closed"]]
            inv.row("lab150",family+"/"+label,"v12-lab150:report.json#forward",lab["launch"],lab["end"],
                    trades=journal if len(journal)==acc["closed"] else None, at="exit_time" if part else "end_ms",
                    closed=acc["closed"], realized=acc["realized"], total=acc["net"], dd=acc["dd"],
                    latest=max((x["exit_time"] for x in journal),default=None) if part else None,
                    cost=V12_COST if part else VOL_COST, kind="Forschungsvariante", complete=True,
                    proxy=proxy, backtest=history_note, note="Nur letzte 5 Ausstiege gespeichert." if part and acc["closed"]>5 else "")
    p = lab["portfolio"]
    inv.row("lab150","portfolio","v12-lab150:report.json#portfolio",lab["launch"],lab["end"],
            total=p["net"], realized=p["realized"], kind="Vergleich", note="Gewichtet, kein eigenes Tradejournal.")
    trio = inv.branch("v12-lab155","trio.json")
    frame = trio["forward"]
    for coin, accounts in [*frame["markets"].items(),("total",frame["totals"])]:
        for param, acc in accounts.items():
            h = trio["history"]["totals"] if coin=="total" else trio["history"]["markets"][coin]
            inv.row("lab155",coin+"/"+param,"v12-lab155:trio.json#forward",frame["start"],frame["end"],
                    closed=acc["closed"], realized=acc["realized"],total=acc["net"],dd=acc.get("dd"),
                    cost=VOL_COST,kind="Trio-Vergleich",complete=True,
                    backtest=f"v12-lab155:trio.json history {h[param]['net']:.2f} USDT")


def verify_spot(exits):
    """Second calculation from observed book, costs and fills. No funding on spot."""
    if len({x["eventId"] for x in exits}) != len(exits):
        return False
    for t in exits:
        q, x = t["entryQuote"], t["lastExitQuote"]
        entry = Decimal(t["costUSDT"])
        if "unspentQuote" in q and Decimal(q["budget"])-Decimal(q["unspentQuote"]) != entry:
            return False
        if not (t["entryAt"] <= t["exitAt"] and Decimal(t["sellBase"]) == Decimal(x["fullSizeBase"])):
            return False
        fee = Decimal(q.get("exitFeeBps",q["feeBpsAssumption"])) / 10000
        if abs(Decimal(x["grossUSDT"])*(1-fee)-entry-Decimal(t["netPnlUSDT"]))>Decimal("0.00000001"):
            return False
    return True


def runner(inv):
    job="top100-runner-paper"
    def account(name, file, a, summary):
        exits = a["closed"]
        ok = verify_spot(exits)
        note = (f"{len(a['positions'])} offen, {sum(bool(t.get('exitQuoteFailures')) for t in exits)} "
                "Abschlüsse mit zwischenzeitlichen Kurslücken. Kein Latenzaufschlag.")
        if not ok:
            note += " Abweichung im Abgleich der Ausstiege."
        fee = a.get("feeBpsPerSide")
        if exits:
            q = exits[0]["entryQuote"]
            fee = str(q["feeBpsAssumption"])+"/"+str(q.get("exitFeeBps",q["feeBpsAssumption"]))
        inv.row(job,name,file+".json",a["startedAt"],a["asOf"],trades=exits,
                activity=max((p["entryAt"] for p in a["positions"].values()), default=None),
                at="exitAt",pnl="netPnlUSDT",closed=summary.get("closed"),realized=summary["realizedUSDT"],
                total=number(summary["liquidationEquityUSDT"])-1000 if summary.get("complete") else None,
                dd_cash=summary.get("observedMaxDrawdownUSDT"),complete=ok,
                cost=f"OKX Spot Buchgröße, {fee} bp Kauf/Verkauf, kein Funding",note=note)
    account("Runner","top100-runner-paper",inv.get("top100-runner-paper"),inv.get("top100-runner-audit")["portfolio"])
    account("Early","top100-runner-early-state",inv.get("top100-runner-early-state")["account"],
            inv.get("top100-runner-early")["portfolio"])
    stable=inv.get("top100-runner-stable-ab-state")
    breadth=inv.get("top100-runner-breadth")
    for group, data in [("Stable",stable),("Breadth",breadth),("runnerFees",breadth["runnerFees"]),("runnerV2",breadth["runnerV2"])]:
        summary=data.get("summaries",data.get("summary"))
        for k, a in data["accounts"].items():
            account(group+"/"+k,"top100-runner-"+("stable-ab-state" if group=="Stable" else "breadth"),a,summary[k])
    capacity=inv.get("top100-runner-capacity")
    opened={key:e["position"]["entryAt"] for key,e in capacity["episodes"].items() if e["status"]=="open"}
    exits=[d["trade"] for d in capacity["episodes"].values() if d["status"]=="closed"]
    summary=capacity["closedSummary"]
    inv.row(job,"Kapazität","top100-runner-capacity.json",capacity["startedAt"],capacity["asOf"],
            activity=max(opened.values(), default=None),
            trades=exits,at="exitAt",pnl="netPnlUSDT",closed=summary["count"],realized=summary["hypotheticalNetUSDT"],
            cost="OKX Spot 20 bp/Seite + Buch",kind="Gegenprobe",complete=False,
            note="Nicht ausgeführte Einzelchancen ohne Portfoliogrenze. Kein eigenständiger Bot.")
    rank=inv.get("top100-runner-rank-comparison")
    for k in ("top100","top50"):
        a=rank[k]
        inv.row(job,"Rang/"+k,"top100-runner-rank-comparison.json",rank["startedAt"],rank["asOf"],
                activity=opened[a["openEventId"]] if a["openEventId"] else None,
                closed=a["closed"], realized=a["realizedNetUSDT"],cost="OKX Spot + Buch",trades=[x for x in exits if x["eventId"] in a["selectedEventIds"]],at="exitAt",pnl="netPnlUSDT",
                kind="Vergleich", complete=True, note="Selektion aus verpassten Chancen.")


def bitcoin(inv):
    def ledgers(job, data, books, start, through, prefix="", hist=None):
        for name, book in books.items():
            for mode in ("compound","fixed"):
                a=book[mode]
                unverified=sum(bool(t.get("unverifiedFundingHours")) for t in book["trades"])
                trades=[dict(exit_time=t["exitBar"],net=t["net"][mode]) for t in book["trades"]]
                if mode=="compound" and hist:
                    h=hist["accounts"][name]
                    bt=f"historical.accounts.{name} n={h['closed']} Netto inkl. offen {h['equity']-1000:.2f}"
                else:
                    bt=""
                frozen = (job == "btc-compound-paper" and (name == "Long" or prefix == "longStop/")
                          and book.get("position") is None
                          and (book.get("decision") or {}).get("reason") == "Archiviert – keine neuen Einstiege")
                inv.row(job,prefix+name+"/"+mode,job+".json",start,through,archive=frozen,
                        activity=book["position"]["entryBar"] if book["position"] else None,
                        closed=a["closed"],trades=trades,realized=a["balance"]-1000,
                        total=a["equity"]-1000,dd=a["drawdown"]*100, complete=not unverified,
                        cost=VOL_COST,backtest=bt,cutoff=data.get("forwardEnd",data.get("end")),
                        note=("Bereits archiviert, neue Einstiege gesperrt. " if frozen else "") +
                             f"{unverified} Abschlüsse mit ungeklärtem Funding. " +
                             ("Kerzen nachgeholt." if data.get("catchups") else "Kerzenmodell."))
    h=inv.get("btc-regime-hybrid")
    ledgers("btc-regime-hybrid",h,h["forward"]["ledgers"],h["forwardStart"],h["forward"]["through"],hist=h["historical"])
    h=inv.get("btc-hybrid-short-exception")
    ledgers("btc-hybrid-short-exception",h,h["books"],h["start"],h["through"])
    h=inv.get("btc-compound-paper")
    ledgers("btc-compound-paper",h,h["bots"],h["start"],h["asOf"])
    l=h["longStopComparison"]
    ledgers("btc-compound-paper",h,l["arms"],l["start"],h["asOf"],prefix="longStop/")
    x=h["shortExitComparison"]
    for arm in ("control","challenger"):
        pairs=[dict(net=p["control"]["net"] if arm=="control" else p["challengerRealizedNet"],
                    at=p["control"]["exitBar"] if arm=="control" else max(t["bar"] for t in p["legs"])) for p in x["pairs"]]
        inv.row("btc-compound-paper","shortExit/"+arm,"btc-compound-paper.json#shortExitComparison",
                x["start"],h["asOf"],trades=pairs,at="at",closed=x["summary"]["completedPairs"],
                complete=all(p["fundingComplete"] for p in x["pairs"]),cost=VOL_COST,kind="Gepaarter Vergleich")
    report = (inv.main / "research/BTC-ENTRY-QUARTILE.md").read_text()
    row2025 = next(x for x in report.splitlines() if x.startswith("| 2025 | Normal |"))
    cells = [x.strip().replace("−","-") for x in row2025.split("|")]
    yearly = {"original": (cells[3],number(cells[4])), "quartile": (cells[6],number(cells[7]))}
    for name in ("btc-direction-forward","btc-entry-quartile-forward"):
        a=inv.get(name)
        terms=a.get("terms",a)
        rule=terms if "engine" in terms else a["rules"]
        if rule["engine"] != "a4bbe38d2c28fe56760864f7a67b5aff158de9d9":
            raise ValueError("unmatched BTC engine")
        if "rules" in a and [rule[k] for k in ("riskUSDT","grossCapUSDT","feePerSide","slipPerSide")] != [5,500,0.0005,0.0003]:
            raise ValueError("unmatched BTC cost or sizing rule")
        for k,b in a.get("matchedAccounts",a.get("accounts")).items():
            if "trades" in a:
                entries = [e for e in a["trades"][k] if e["exitAt"]]
            else:
                eps=a["episodes"]
                displaced = {(t["entryAt"],t["side"]) for t in eps["displaced"]}
                group = (eps["passed"]+eps["rejected"] if k=="original" else
                         [t for t in eps["passed"] if (t["entryAt"],t["side"]) not in displaced]+eps["additional"])
                entries = [dict(exitAt=t["exitAt"],netUSDT=t["net"]) for t in group if t["exitAt"]]
            n, test = yearly.get(k, (None,None))
            inv.row("btc-entry-forward",name+"/"+k,name+".json",terms["start"],a["through"],
                    closed=b["closed"],trades=entries,pnl="netUSDT",at="exitAt",realized=b["realizedNetUSDT"],
                    total=b["equityUSDT"]-1000,dd=b["maxDrawdown"]*100,cost=VOL_COST,
                    backtest=f"main:research/BTC-ENTRY-QUARTILE.md 2025 OKX normal n={n}" if n else "",
                    annual=test, note="Zwei Starts derselben Kontrolle. Grundlage für directional im Folgejob." if n else "",
                    complete=b["fundingVerified"],cutoff=terms["end"])
    f=inv.get("btc-funding-carry")
    for k,acct in f["accounts"].items():
        # A first-hour entry follows uniquely from holding all 90 subsequent settlements.
        first = (acct["entries"] == 1 and acct["exits"] == 0 and acct["quantity"] > 0
                 and acct["settlementsHeld"] == acct["observations"]-1)
        if acct["entries"] and not first:
            raise ValueError("carry requires individual entry timestamps")
        inv.row("btc-funding-carry",k,"btc-funding-carry.json",f["start"],acct["decisionAt"],
                activity=f["start"]+3600000 if first else None,
                closed=acct["exits"],realized=acct["pnl"] if not acct["quantity"] else None,
                total=acct["pnl"],dd=acct["drawdown"]*100,cost="Spot 13 bp + Perp 8 bp + Funding",
                complete=True,note=f"{f['phase']}, {acct['entries']} Einstiege, Restmenge {acct['quantity']} BTC.")
    f=inv.get("btc-fear-forward")
    inv.row("btc-fear-forward","BTC Fear","btc-fear-forward.json",f["activation"],f["generatedUTC"],
            closed=0 if not f["episodes"] else None,realized=f["closedNet"],complete=f["indexFresh"],
            cost="Keine Episoden")
    f=inv.get("btc-intermarket-paper")
    for k in ("baseline","context"):
        trades=[dict(net=x["net"],exit_time=x["exit"]["exchangeAt"]) for x in f["days"].values()
                if "net" in x and (k=="baseline" or x["context"]["allow"])]
        inv.row("btc-intermarket-paper",k,"btc-intermarket-paper.json",min(f["days"]),f["lastCheckedAt"],
                trades=trades,realized=f["summary"]["baselineAllNet" if k=="baseline" else "pairedFilterNet"],
                complete=not f["failures"],cost="Spot 10 bp + 3 bp Slippage/Seite + Spread",
                note="Start = erste Entscheidung. Je Episode 100 USDT.")
    f=inv.get("btc-grid-paper")
    for k,b in f["accounts"].items():
        a=f["accountStates"][k]
        inv.row("btc-grid-paper",k,"btc-grid-paper.json",1795881600000,f["asOf"],
                total=a["equity"]-1000,dd=a["drawdownFraction"]*100,dd_cash=a["drawdown"],
                cost="Spot 10 bp, 3 bp Durchdringung", archive=True,
                note=f"{b['cycles']} Zyklen, {b['fills']} Fills. Keine abgeschlossene Einzel-PnL-Reihe.")
    for k,b in f["decemberWindow"]["arms"].items():
        window=f["decemberWindow"]
        inv.row("btc-grid-paper","Dezember/"+k,"btc-grid-paper.json#decemberWindow",window["startInclusive"],
                window["valuationAt"],total=b["markToMarket"]["equity"]-1000,
                dd=b["drawdownFraction"]*100 if b["drawdownFraction"] is not None else None,dd_cash=b["drawdown"],
                kind="Vergleich", archive=True, note=f"{b['cycles']} Zyklen, {b['fills']} Fills.")
    f=inv.get("btc-scalp-paper")
    inv.row("btc-scalp-paper","BTC 1m","btc-scalp-paper.json",f["start"],f["asOf"],closed=f["closed"],
            total=f["balance"]-1000,cost="Vor Funding",archive=True,
            latest=max(t["exitBar"] for t in f["trades"]),
            note=f"Nur {len(f['trades'])} letzte Einträge. Saldo vor Funding.")
    for k,b in f["timeoutComparison"]["arms"].items():
        inv.row("btc-scalp-paper","Timeout/"+k+"m","btc-scalp-paper.json#timeoutComparison",
                f["timeoutComparison"]["start"],f["asOf"],closed=b["closed"],total=b["balance"]-1000,
                cost="Vor Funding",kind="Vergleich",archive=True)
    for k,a in f["entryTimingResults"].items():
        inv.row("btc-scalp-paper","Timing/"+k,"btc-scalp-paper.json#entryTimingResults",through=f["asOf"],
                closed=a["closed"],realized=a["pnl"],cost="Vor Funding",kind="Teilmenge",archive=True)
    for name in ("btc-macd-ema200-forward","xrp-confirmation-forward"):
        f=inv.get(name)
        for k,a in f["accounts"].items():
            deals=[x[k] for x in f["events"].values() if x.get(k,{}).get("status")=="closed"]
            inv.row(name,k,name+".json",f["start_ms"],f["next_ms"],closed=a["trades"],trades=deals,
                    at="exit_ms" if name.startswith("btc") else "exit_bar_ms",realized=a.get("realized_net"),
                    total=a["equity"]-1000,dd=a["drawdown_pct"],complete=True,
                    cost="Gebühren + Slippage + Funding (Näherung)")
    f=inv.get("btc-macd-trend-paper")
    for arm in ("control","filtered"):
        inv.row("forward-pair-funding","btc-macd-trend/"+arm,"btc-macd-trend-paper.json",f["start"],f["asOf"],
                cost="Vor Funding",note=f"{f['completedIntervals']} Intervalle, {arm} vor Funding "
                f"{f[arm+'NetBeforeFunding']:.4f}, keine Ausführungen.")


def other(inv):
    d=inv.get("fib-demo")
    for mode in ("demo","paper"):
        for frame in sorted(d["frames"]):
            ts=[t for t in d[mode] if t["frame"]==frame]
            closed=[t for t in ts if t["state"]=="closed"]
            demo=mode=="demo"
            key="demoNetUSDC" if demo else "net"
            inv.row("okx-fib-demo",mode+"/"+frame,"fib-demo.json#"+mode,min((t["bar"] for t in ts),default=None),d["asOf"],
                    activity=max((t["entryFillAt"] for t in ts if t.get("entryFillAt")), default=None) if demo else None,
                    latest=max((t["exitCandleAt"] for t in closed if t.get("exitCandleAt")), default=None) if not demo else None,
                    gaps=not demo and any(not t.get("exitCandleAt") for t in closed),
                    trades=[t for t in closed if t.get(key) is not None],closed=len(closed),
                    at="exitFillAt" if demo else "exitCandleAt",pnl=key,
                    kind="OKX Demo" if demo else "Schatten",currency="USDC",complete=demo,
                    cost="Demo-Fills + Gebühren + Funding" if demo else "Nur 5 bp/Seite, vor Funding und Slippage",
                    note="Start = erster erfasster Setup-Balken." if ts else "Keine Setups erfasst.")
    d=inv.get("okx-filter-demo")
    inv.row("okx-short-filter","grid_macd_1_base","okx-filter-demo.json",through=d["asOf"],
            currency="USDC",kind="Demo",note="manage_only. Keine Sessionhistorie im Bericht.")
    d=inv.get("okx-swing-demo")
    inv.row("okx-swing-demo","Pilot","okx-swing-demo.json",through=d["asOf"],kind="Demo",note=d["action"])
    d=inv.get("okx-rejection-paper")
    for key in ("historyFilter","control"):
        a=d[key]
        inv.row("okx-rejection-paper",key,"okx-rejection-paper.json",1795881600000,d["asOf"],
                closed=a["closed"],total=a["equity"]-1000,dd=a["drawdownFraction"]*100,
                cost="Gerundetes Aggregat, Fundingmodell")
    d=inv.get("paired-exit")
    for key,a in d["accounts"].items():
        inv.row("paired-exit",key,"paired-exit.json",d["start"],d["evaluatedThrough"],
                total=a["equity"]-1000, note=f"{a['entries']} Einstiege, {a['open']} offen. Teilverkäufe möglich.")
    d=inv.get("fib-swing-paper")
    for arm,a in d["arms"].items():
        for key,balance in a["balances"].items():
            inv.row("fib-swing-paper",arm+"/"+key,"fib-swing-paper.json",d["start"],d["asOf"],
                    closed=a["closed"],cost="Vor Funding",note=f"Saldo {balance:.2f} USDT")
    d=inv.get("fib-confirmation-forward")
    for arm in ("confirmed","immediate"):
        inv.row("forward-pair-funding","fib/"+arm,"fib-confirmation-forward.json",d["start"],d["asOf"],
                currency="USD",note=f"{d['summary']['paired']} Paar, {d['summary']['unresolved']} ungeklärt.")
    d=inv.get("wld-breakout-forward")
    test=inv.get("wld-gate-60d")["accounts"]["baseline"]
    for k,a in d["accounts"].items():
        inv.row("wld-breakout-forward",k,"wld-breakout-forward.json",d["start_ms"],d["next_ms"],
                trades=a["ledger"],at="exit_bar_ms",closed=a["trades"],realized=a["net"],
                total=a["total_net"],dd=a["drawdown_pct"],complete=True,
                backtest=f"wld-gate-60d.json baseline {test['trades']} Trades {test['net']:.2f} USDT",
                cost="8 bp Gebühr + 5 bp Impact/Seite + Funding",note=f"{d['catchup_bars']} Kerzen nachgeholt.")
    d=inv.get("wallet-paper")
    for arm in ("copy","confirmation"):
        accepted=[t["decisionAt"] for t in d["confirmation"]["decisions"].values() if t["accepted"]]
        events=[t["at"] for t in d["events"] if t["delta"]] if arm=="copy" else accepted
        inv.row("wallet-paper",arm,"wallet-paper.json",d["start"],d["lastObserved"],closed=d[arm]["closed"],
                activity=max(events,default=None), gaps=bool(d["gaps"] or d["skipped"]),
                empty_evidence=arm=="confirmation" and not accepted,
                cost="Vor Funding",note=f"manage_only, {d['gaps']} Beobachtungslücken, {d['skipped']} ausgelassen.")
    d=inv.get("whale-copy-forward")
    for arm,a in d["books"]["accounts"].items():
        s=d["summary"][arm]
        inv.row("whale-copy-forward",arm,"whale-copy-forward.json",d["startedAt"],d["checkedAt"],
                activity=max((t["at"] for t in a["fills"]),default=None),
                trades=a["cycles"],at="end",closed=s["closed"],realized=s["realizedNet"],total=s["equity"]-1000,
                dd_cash=s["maxDrawdownUSDT"],cost="Buch + Takergebühr + Funding",complete=s["fundingVerified"])
    d=inv.get("short-radar")
    mt=d["marketTrend"]
    day=mt["daytrader"]
    position=day.get("position")
    daily=[dict(net=math.fsum(t["pnlBeforeFundingUSDT"] for t in x["fills"]),
                exit_time=max(t["at"] for t in x["fills"])) for x in day["trades"]]
    inv.row("short-radar","Daytrader","short-radar.json#marketTrend.daytrader",through=d["asOf"],
            activity=max([position["observedAt"]]+[t["at"] for t in position["fills"]]) if position else None,
            closed=day["closedCount"],trades=daily,realized=day["realizedBeforeFundingUSDT"],
            cost="Vor Funding",note="Vorläufig. Funding fehlt. Tages-DD ist kein Kampagnen-DD.")
    tp=d["daytraderDashboard"]["tp1ForwardComparison"]
    inv.row("short-radar","TP1","short-radar.json#daytraderDashboard",day["tp1ShadowStudy"]["registeredAt"],
            d["asOf"],cost="Vor Funding",kind="Gepaarter Vergleich",
            note=f"{tp['paired']} Paare, Differenz {number(tp['differenceUSDT']):.4f} USDT.")
    for name in ("breadth","pullback","slowShort","marketTrend"):
        a=mt if name=="marketTrend" else mt["entryComparison"][name]
        inv.row("short-radar",name,"short-radar.json#marketTrend",through=d["asOf"],closed=a.get("closedCount"),
                realized=a.get("realizedBeforeFundingUSDT"),cost="Vor Funding",archive=True,
                note="Andere Einstiege laut entryPolicy archiviert.")
    a=d["dailyChannel"]
    inv.row("short-radar","dailyChannel","short-radar.json#dailyChannel",a["start"],a["checkedAt"],
            closed=a["closed"],archive=True)
    for k in ("immediate","retest"):
        a=d["shortComparison"]
        inv.row("short-radar","shortComparison/"+k,"short-radar.json#shortComparison",a["registeredAt"],
                a["asOf"],closed=a["summary"][k]["account"]["closed"],cost="Vor Funding", archive=True)
    for k,a in d["pumpReversal"].items():
        inv.row("short-radar","pumpReversal/"+k,"short-radar.json#pumpReversal",through=a["asOf"],
                note=f"{len(a['events'])} Signale, kein vollständiger Tradebeleg.",kind="Beobachtung")
    d=inv.get("hyperliquid-mm-shadow")
    for coin in sorted({k for x in d["sessions"] for k in x["observations"]}):
        inv.row("hyperliquid-mm-shadow",coin,"hyperliquid-mm-shadow.json",through=d["asOf"],
                kind="Szenarien",note=f"Nur {len(d['sessions'])} von {d['totalSessions']} Sitzungen, keine Ausführungen.")
    etf=(inv.paper/"etf-forward-scorecard.md").read_text()
    for label, amount, net, pct in re.findall(r"^\| ([^|]+) \| ([-.\d]+) \| ([-.\d]+) \| ([.\d]+) % \|",etf,re.M):
        inv.row("multiasset-trend",label,"etf-forward-scorecard.md","2026-12-07","2026-12-29",
                total=net,currency="USD",dd=pct,cost="10 bp pro Kauf/Verkauf, kein Funding",
                note="16 gemeinsame Handelstage, kein Einzeljournal.", cutoff="2027-01-08")
    d=inv.get("solana-insentos-shadow")
    for axis in ("completed","holderBurnCompleted"):
        for arm,a in d[axis].items():
            inv.row("solana-insentos-shadow",axis+"/"+arm,"solana-insentos-shadow.json",through=d["asOf"],
                    currency="USDC",note=f"{a.get('alerts','–')} Meldungen. Kein Exitjournal.")
    for job,link,variants in (
        ("launch-short-paper","artifact:launch-short.json",("failedPump","continuedSelling")),
        ("low-volatility-rank-weighted-v2-prospective","main:research/LOW-VOLATILITY-RANK-WEIGHTED-V2-FORWARD-COHORT-20261205.json",("rank weighted v2",)),
        ("newcomer-wave-pair","artifact:wave-pair.json",("early","wave","persistent")),
        ("pullback-buyflow-paper","pullback-buyflow.json",("A","B","C")),
    ):
        for k in variants:
            inv.row(job,k,link,currency="",note="Kein auswertbares Journal im Datenstand.")
    report=json.loads((REPORT/"forward-20261226.json").read_text())
    for arm in report["summary"]:
        label = "invers" if arm["reverse"] else "direkt"
        inv.row("forward-lab",f"{arm['idea']}/{label}/{arm['minutes']}m","artifact:17885161395/prospective/report.json",
                report["start"],report["cutoff"],cutoff=report["end"],kind="Historische Gegenprobe",
                closed=arm["n"],realized=arm["net"],cost="7 bp/Seite + Funding",latest=arm["last"],
                note=f"Stand 26.12., Lauf 51878864258. Doppelter Kostensatz {arm['stress']:.2f} USDT. "
                     "Lauf 52656459513 fehlgeschlagen, kein neues Artefakt. Kein fortgeschriebenes Konto.")
        line = inv.variants[-1]
        line.update(profit_factor=arm["profit_factor"],ex_top3=arm["ex_top3"], evidence="Historische Einzelsumme")
    d=inv.get("emerging-spot-paper")
    for arm, a in d["arms"].items():
        inv.row("emerging-spot-paper-forward",arm,"emerging-spot-paper.json",through=d["generatedAt"],
                currency="USDC",cost="Spot 20 bp/Seite, unbestätigt",
                note="Teildaten veraltet, keine belegte Beobachtung. Erfolgreicher Job aktualisiert den Bericht nicht zwingend.")
    for arm in ("G","H","I"):
        inv.row("paper-elder-chandelier",arm,"artifact:technical-paper.json",currency="USDC",
                note="Technische Vergleichsgruppe, aktuelles Ergebnis fehlt.")
    d=inv.get("paper-g-45470459543")
    inv.row("paper-guarded-wave-g","G","paper-g-45470459543.json",through=d["updatedAt"],
            currency="USDC",closed=d["G"]["closed"],realized=d["G"]["realizedUsdc"],
            note="Ein archivierter Lauf, 3 offen, keine vollständige Kampagne.")
    for name in ("holder-45900543591-2","holder-46023156198-1"):
        d=inv.get(name)
        for arm in ("Fixed","Trailing"):
            inv.row("small-pool-trailing",arm+"/"+str(d["source"]["runId"]),name+".json#exits",
                    through=d["holder"]["updatedAt"],currency="USDC",closed=d["exits"]["bothClosed"],
                    realized=d["exits"]["paired"+arm+"NetUsdc"],kind="Gepaarter Vergleich",
                    note="Nur zusammen geschlossene Paare des archivierten Laufs, letzter verfügbarer Versuch.")
    for job, names, source in (
            ("forward-tracker", ("D2","D3","D2-OI"), "meridian-forward.json"),
            ("forward-tracker", ("MT",), "meridian-forward-mt.json"),
            ("forward-tracker", ("Listing-Short",), "meridian-forward-listing.json"),
            ("d2-okx-demo", ("D2-Executor",), "okx-demo-d2.json"),
            ("v4-stage-b", ("Funding Spread V4 Stage B",), "v4-funding-spread-stage-b.json")):
        for name in names:
            inv.row(job,name,source,currency="",protected=True,kind="Schutzbereich",
                    note="Aus Bewertung und Maßnahmen ausgenommen.")


if __name__=="__main__":
    main()
