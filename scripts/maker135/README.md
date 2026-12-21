# V12.135 | Offline replay of one pinned decision

No live capture, trading, scheduler, keys or account writes. Use only a trusted
original paper receipt. An independently sampled book or shadow run cannot
replace that receipt. The decision must have been pinned before later evidence
was available. A hash binds supplied inputs, but cannot prove their origin,
time of collection, completeness or lack of selection bias.

Run from repository root with Python 3.

    python3 scripts/maker135/capture.py bundle.json DECISION_SHA256
    python3 -m unittest discover -s scripts/maker135

Use repeatable --seen CANDIDATE for previously evaluated IDs. The caller
must retain these IDs across runs. Identity is V12.103 / coin / signal cutoff,
independent of later observations. No persistent registry is written.
The CLI reads one JSON bundle up to 16 MiB. See test_capture.fixture for
a synthetic example. Compute the external pin with capture.digest(decision)
on the trusted original data (sorted compact JSON with ASCII escaping).

* decision contains origin "original", end (UTC ms), original event, full
  previous paper state before, all original bars, contracts and books by
  coin. Replay uses engine108.advance on a copy, including the original
  signal ordering, prior reservations and correlation checks. For earlier
  orders and holdings provide trades and funding by coin with complete,
  instId, start_ms, end_ms and rows exactly as requested by engine108.
* observations contains decision_sha256, placement_book, entry_tape,
  exit_book and funding per maker134/README.md. All available books must
  have increasing integer seqId. A sequence reset is treated as unknown.
  Reuse feed108's normalized base sizes, timestamps and trade IDs. Its
  funding rows alone cannot attest the full grid required for valuation.
  M-LS18 forward.py compares day samples and does not provide the original
  decision or per-candidate sizing. Neither feed is called here.
* Only an exact replay of a marketable block can reach the offline study.
  Inspect status and reason. Missing matches, gaps and unvalued fills are
  never break-even trades. Only complete tape can support no_fill. The
  packet and comparison describe a single simulated opportunity.

The ONDO archive events/50844313729-1.json at 486f550 has an aggregate
event only. It remains unmatched. Do not construct missing inputs from
later market data or use this result to change a production threshold.
