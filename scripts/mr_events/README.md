# Meridian Research MR01–03

Read-only market research. No orders, signals or portfolio connections.
Run with Python 3.11+ from the repository root in an isolated working directory.

    python3 -m unittest discover -s scripts/mr_events -v
    python3 scripts/mr_events/research.py

MR events runs every three hours at minute 23 UTC on main. Each main run
restores the latest retained main capture, including outage diagnostics. PR runs use fresh databases.
Download the mr-events artifact (30 days per copy). Keep a separate backup for
long-term retention. After expiry the workflow warns and begins a new history. The first run starts observation, with no backfilled knowledge.

* MR01 stores versions in out/events.db. Use archive.as_of(db, epoch_seconds)
  for what was known at a UTC cutoff. Check the checks table separately for
  failed feeds and gaps. out/events.jsonl shows the latest known version per
  source and key. first_seen and version_seen are local observation times.
  out/status.json describes the current fetch. A failed feed retains older
  observations marked feed_failed. All feeds down fails the job.
* MR02 captures the latest page of OKX public announcements (region-dependent)
  and Binance listing and delisting categories (20 each). Bursts or outages
  can leave gaps. published_ms is publication time, not the trading start.
  Inspect the linked article. A category may cover migrations or other products.
  Cross-venue mentions are not independent confirmations.
* MR03 uses [TokenUnlocks](https://tokenunlocks.org/api/) daily estimates.
  The identity is provider token ID and calendar day, never just ticker.
  pct_of_circulating is planned units divided by current circulation times 100
  as supplied by the provider. A missing ratio stays unknown. no_longer_listed
  means absent from the latest calendar, not necessarily cancelled or executed.
  reported_supply_change measures (to/from - 1) times 100 and cannot establish
  a release or sale. Verify project disclosures before drawing conclusions.
