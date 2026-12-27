"""ECO46: decompose eight recorded ALGO 240 paper events, UTC milliseconds.
The nominal schedule is a reference grid, never an inferred trigger or queue time.
GitHub workflow blob checked manually at the four first-checkout revisions.
No strategy calls, network or order adapter.
"""
from datetime import datetime
from hashlib import sha256
from pathlib import Path
from statistics import median
import json

BASE = Path(__file__).resolve().parents[1]
PINS = {
    'proof/logs.json': '58c399e4b439e6a906b61c1ecc2b3bfb7f013283bc82d5f0356140fc698edaf4',
    'proof/algo.txt': '855faa96b484e302e8797c2dfcb95359fc05140b1bada57e62bd40a84a1fbf20',
    'events40.json': '422b338045345de9056de8302ecfb3211634f6321313b851a749eba6ec273640',
    'src/times.tsv': '957532c818e82b0a893ee421470c2c3472a77ba0c03c772e7217ceb1bb5f1d43',
    'tape40/completion.json': 'ea56366b65702df493545323d875dbda1d0e482abb6bbf227a91e1cf4ad56d20',
}
WORKFLOW = '.github/workflows/algo-240.yml'
BLOB = '5eaa5ab8548c4ae4daba51b2a64a18fa163ecb9c'
MINUTES = (5, 20, 35, 50)
BAR = 900000
RESERVE = 90000


def check(ok):
    if not ok:
        raise ValueError("Inconsistent ALGO timing evidence")


def read(name):
    raw = (BASE/name).read_bytes()
    check(sha256(raw).hexdigest() == PINS[name])
    return raw.decode()


def ms(t):
    check(t.endswith('Z'))
    dt = datetime.fromisoformat(t)
    return int(dt.timestamp()) * 1000 + dt.microsecond // 1000


def stages(at, first, cmd, result, observed_until):
    check(all(type(x) is int for x in (at, first, cmd, result, observed_until)))
    check(at % BAR == 0 and observed_until == at + BAR)
    eligible = observed_until + RESERVE
    check(at <= first <= cmd < result and eligible <= cmd < eligible + BAR)
    hour = eligible // 3600000 * 3600000
    slot = min(hour + m*60000 for m in (*MINUTES, 60 + MINUTES[0])
               if hour + m*60000 >= eligible)
    return dict(model_ms=at, eligible_ms=eligible, slot_ms=slot,
                first_log_ms=first, command_ms=cmd, output_ms=result,
                structural_ms=eligible-at, grid_ms=slot-eligible,
                slot_to_log_ms=first-slot, log_to_command_ms=cmd-first,
                slot_to_command_ms=cmd-slot, wait_ms=cmd-at,
                process_ms=result-cmd, queue_ms=None, actual_fill_ms=None)


def run():
    code = read('proof/algo.txt')
    check('end=(int(time.time()*1000)-90000)//BAR*BAR' in code)
    jobs = json.loads(read('proof/logs.json'))
    done = {r[0]:r[1:3] for r in json.loads(read('tape40/completion.json'))}
    events = {e['cmd']:e for e in json.loads(read('events40.json'))['algo']}
    commands = [(int(r), int(j), t) for r, j, t, p in
                (x.split('\t') for x in read('src/times.tsv').splitlines())
                if p == 'scripts/reversal240/paper.py']
    check(len(commands) == len(jobs) == len(events) == len(done) == 8)
    rows = []
    for rid, jid, first, command, rev in jobs:
        commands.remove((rid, jid, command))
        e = events.pop(ms(command))
        output, until = done.pop(rid)
        row = stages(e['at'], ms(first), ms(command), ms(output), until)
        check(row['wait_ms'] == e['wait_ms'] and row['process_ms'] == e['process_ms'])
        check(row['output_ms'] == e['result'])
        rows.append(dict(n=e['n'], leg=e['leg'], run_id=rid, job_id=jid, rev=rev, **row))
    check(len({x['rev'] for x in rows}) == 4)
    check({(x['n'], x['leg']) for x in rows} ==
          {(n, leg) for n in range(1,5) for leg in ('entry','exit')})
    keys = ('structural_ms','grid_ms','slot_to_log_ms','log_to_command_ms',
            'slot_to_command_ms','wait_ms','process_ms')
    summary = {leg:{k:median(r[k] for r in rows if r['leg']==leg) for k in keys}
               for leg in ('entry','exit')}
    return dict(rows=rows, medians=summary, workflow=WORKFLOW, blob=BLOB,
                nominal_minutes=MINUTES, trigger_unknown=True, state='BLOCKED')


if __name__ == '__main__':
    print(json.dumps(run(), indent=2))
