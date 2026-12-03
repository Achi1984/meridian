# Post-surge spot price paths

The offline study records the first publication that shows a close at least 10% above a prior close within one hour. The two closes must be on the same verified spot market with positive-volume, consecutive five-minute evidence between them. The lowest qualifying baseline wins, with ties going to the earliest close. Another episode requires twelve consecutive five-minute observations proving the full trailing-hour test below threshold. An uncertain published rank consumes the price episode and is reported outside the certified independent cohort. A later eligible print during the same rally does not become a new detection.
This is a descriptive archive replay, not an alert, order, execution, classifier or scanner-scheduling change. Fixed peg/wrapper exclusions are not a complete point-in-time altcoin taxonomy.

The one- and four-hour horizons end relative to the detection candle close. Their grid starts at the first five-minute close strictly after publication; delayed publication can therefore leave fewer than 12 or 48 closes in the horizon. Returns and close-based excursions use the detection close as reference. Only direct, independently published observations of the original asset and route supply future closes, even if its rank changes. A first touch observed along a gap-free prefix may be shown before maturity. Cohort first-touch totals use complete horizons only. The publication timestamp, observed close timestamps and evidence commits are included in the JSON.

## Pinned development example

From the repository root, with the data-branch objects available locally, run:

```sh
git fetch --no-tags origin paper-dashboard-data
PYTHONDONTWRITEBYTECODE=1 python scripts/research/altcoin_post_surge.py --repo . \
  --revision a915c68dc556a99f841bbfec3d6f08e6fdd7890b --limit 153
PYTHONDONTWRITEBYTECODE=1 python -m unittest discover -s test \
  -p 'test_altcoin_post_surge.py' -v
```

The cutoff was December 3, 2026 at 11:51:56 UTC. Across 153 publications the study found one previously known ALGO development episode and zero independent episodes. ALGO's reported rank was 72. Its publication listed a rejected duplicate ID without a full rank-conflict manifest, so membership in the top 100 cannot be independently certified for that publication. The ALGO-USDT spot price observations on OKX were verifiable.

| Observation | Result |
| --- | --- |
| Detection | 0.08248 at 07:25 to 0.09090 at 08:25 UTC (+10.21%). First available at 08:26:53 UTC in `45f0a6862925b9c49c04cae8d211d2ad5318fb8f`. |
| One hour | 12 of 12 closes. Maximum 0.09822 (+8.05%), minimum 0.09015 (−0.83%), endpoint 0.09062 (−0.31%). |
| First threshold | +5% at the 08:45 close, available at 08:46:52 UTC in `5b159ac4c49058b3f8f27dae975b8027be2ba370`. The complete one-hour path was available at 09:26:57 UTC in `b851213da68bd49cbe8962d8d2e56ab8a46b4c15`. |
| Four hours | 41 of 48 closes by cutoff. The four-hour return and completed excursions were unavailable. |

The +5% crossing and the slightly negative one-hour endpoint describe different properties of this price path. This development example supplies no independent estimate of warning precision, attainable fills, returns from holding or profits from shorting.

The machine-readable report with per-close publication clocks and missing
grid closes is
[`research/results/altcoin-post-surge-20261203.json.gz`](../research/results/altcoin-post-surge-20261203.json.gz).
