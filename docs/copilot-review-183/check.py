"""Offline metadata and statistical cross-check; no trading code or raw data."""

import ast
import csv
import io
import math
import subprocess
from decimal import Decimal
from fractions import Fraction
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REVIEW = "debebe0e36ef95f769eab106a7727665df16800b"
STUDY = "76be224287752ed6dc916646055039dbab9f281a"


def git_file(commit, path):
    return subprocess.check_output(
        ["git", "-C", str(ROOT), "show", f"{commit}:{path}"]
    ).decode("utf-8-sig")


def rows(text):
    return list(csv.DictReader(io.StringIO(text)))


def compare(scores, replay):
    wanted = {("early", "2022-23", "7"), ("early", "2022-23", "14"),
              ("OKX", "2024-26", "7"), ("OKX", "2024-26", "14")}
    selected = {}
    for row in rows(scores):
        key = (row["venue"], row["period"], row["bp"])
        if row["mode"] == "183" and key in wanted:
            if key in selected:
                raise ValueError("duplicate score")
            selected[key] = row
    result = {}
    for line in replay.splitlines():
        fields = line.split()
        if fields and fields[0] in ("early", "OKX"):
            venue, bp, algo, rotation, net = fields[:5]
            key = (venue, "2022-23" if venue == "early" else "2024-26", bp)
            if key not in wanted or key in result:
                raise ValueError("unexpected or duplicate replay")
            ref = selected[key]
            if int(algo) + int(rotation) != int(ref["n"]):
                raise ValueError("entry count mismatch")
            if abs(Decimal(net) - Decimal(ref["net"])) > Decimal("0.0000005"):
                raise ValueError("net mismatch")
            result[key] = (int(algo), int(rotation), net, ref["net"])
    if set(selected) != wanted or set(result) != wanted:
        raise ValueError("missing score or replay")
    return result


def identity(path, row):
    if path.startswith("scripts/m13/registry/"):
        return "M13/" + row["id"]
    if path == "scripts/m1415/results.csv":
        if (row["period"], row["market"]) != ("2025", "all"):
            raise ValueError("M14 selection")
        return "M14.11-15/" + row["rule"]
    if path == "scripts/m1495/summary.csv":
        return "M14.91-95/" + row["rule"]
    if path in ("scripts/m1580/summary.csv", "scripts/m1590/summary.csv"):
        return "M15/" + row["rule"]
    if path == "scripts/m17/research2531/trials.csv":
        return "M17/" + row["market"] + "/" + row["rule"]
    if path == "scripts/m19100/scores185.csv":
        if (row["period"], row["bp"]) != ("2024-26", "7"):
            raise ValueError("M19 selection")
        return "M19/" + row["mode"] + "/limited=" + row["limited"]
    if path == "scripts/m19100/scores195.csv":
        if (row["venue"], row["period"], row["bp"]) != ("early", "2022-23", "7"):
            raise ValueError("M19 selection")
        return "M19/" + row["mode"] + "/limited=False"
    if path.startswith("research/m22101/"):
        if (row["era"], row["bp"]) != ("early", "7"):
            raise ValueError("M22 selection")
        if path.endswith("/funding.csv"):
            return "M22/funding/" + row["symbol"] + "/" + row["rule"]
        if path.endswith("/portfolios.csv"):
            return "M22/portfolio/" + row["model"]
    if path in ("research/m23/variants.csv", "research/m23101/accounts.csv",
                "research/m23151/accounts.csv", "research/m2351/accounts.csv"):
        if (row["market"], row["bp"]) != ("early", "7"):
            raise ValueError("M23 selection")
        return "M23/" + row.get("slots", "1") + "/" + row["model"]
    raise ValueError("unknown source " + path)


def check_definitions(text, load):
    definitions = rows(text)
    if len(definitions) != 178:
        raise ValueError("definition count")
    keys, locations, sources = set(), set(), {}
    for item in definitions:
        key = item["definition"]
        commit, path = item["commit"], item["file"]
        number = int(item["row"])
        location = (commit, path, number)
        if key in keys or location in locations or number < 1:
            raise ValueError("duplicate or invalid definition")
        keys.add(key)
        locations.add(location)
        source = (commit, path)
        if source not in sources:
            sources[source] = rows(load(commit, path))
        if number > len(sources[source]) or identity(path, sources[source][number - 1]) != key:
            raise ValueError("source identity: " + key)
    return len(keys), len(sources)


def contains(tree, expression):
    target = ast.dump(ast.parse(expression, mode="eval").body, include_attributes=False)
    return any(ast.dump(node, include_attributes=False) == target for node in ast.walk(tree))


def check_binding(source):
    tree = ast.parse(source)
    funcs = {node.name: node for node in tree.body if isinstance(node, ast.FunctionDef)}
    route = "study185.route(dict(long=within(long), sideways=within(side)), slow, fast, 183)"
    if not any(isinstance(n, ast.Assign) and
               any(isinstance(t, ast.Name) and t.id == "sat" for t in n.targets)
               and contains(n.value, route) for n in ast.walk(funcs["runs"])):
        raise ValueError("missing satellite route")
    analyze = funcs["analyze"]
    ledger = next((n for n in ast.walk(analyze) if isinstance(n, ast.FunctionDef)
                   and n.name == "ledger"), None)
    if ledger is None or [a.arg for a in ledger.args.args] != ["rows", "mode"] or [
            ast.literal_eval(x) for x in ledger.args.defaults] != ["algo_long"]:
        raise ValueError("missing ledger default")
    if not any(isinstance(n, ast.Return) and contains(
            n.value, "core.ledger(dict(algo=algo, long=rows), changes, bp, mode, dummy, False)")
            for n in ast.walk(ledger)):
        raise ValueError("missing unlimited ledger")
    if not any(isinstance(n, ast.Dict) and any(
        isinstance(k, ast.Constant) and k.value == "183"
        and contains(v, "ledger(sat)") for k, v in zip(n.keys, n.values))
        for n in ast.walk(analyze)):
        raise ValueError("missing 183 book")


def tail(n, c, numerator, denominator):
    return Fraction(sum(math.comb(n, k) * numerator ** k *
                        (denominator - numerator) ** (n - k)
                        for k in range(c, n + 1)), denominator ** n)


def plan(limit=1000):
    alpha = Fraction(1, 3560)
    for n in range(1, limit + 1):
        for c in range(n + 1):
            if tail(n, c, 1, 2) <= alpha:
                break
        else:
            continue
        power = tail(n, c, 13, 20)
        if power >= Fraction(4, 5):
            return n, c, tail(n, c, 1, 2), power
    raise ValueError("no solution within limit")


def main():
    base = "docs/decision-183/"
    check_binding(git_file(STUDY, "scripts/m19100/study195.py"))
    scores = git_file(REVIEW, base + "scores195.csv")
    if scores != git_file(STUDY, "scripts/m19100/scores195.csv"):
        raise ValueError("scores differ between commits")
    for key, values in sorted(compare(scores, git_file(REVIEW, base + "replay.txt")).items()):
        print(*key, *values)
    print("definitions, source tables:", *check_definitions(
        git_file(REVIEW, base + "definitions.csv"), git_file))
    n, c, p, power = plan()
    print(f"n={n} c={c} p0={float(p):.12f} power={float(power):.12f}")
    print("Metadata and aggregate comparison only; no raw-data acceptance.")


if __name__ == "__main__":
    main()
