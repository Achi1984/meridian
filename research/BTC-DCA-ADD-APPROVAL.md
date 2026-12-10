# BTC futures add approval study

Frozen before opening the DCA comparison results. Run the existing three rule baselines first. Use the same rule-eligible additional fills and sizes to compare two learned approval policies. The first tranche, exits and costs are common to each pair. The two policies have separate paper accounts and separately fitted weights.

- Train once on resolved BTC-USDT-SWAP episodes from calendar 2024. The label is the rule-based additional tranche's net USDT contribution after modeled fees, slippage and funding. Reject any label whose outcome extends across the January 2025 cutoff. Omit unverified funding from training if coverage is incomplete.
- Evaluate the frozen model on calendar 2025. This is a retrospective chronological holdout for this study. Carry no fitted quantity, mean, scale or label from 2025 into training. Retain all baseline episodes in test equity, including those with no add. Report open exposure separately.
- At each arm's first eligible add decision, use the three side-adjusted returns over 1, 6 and 24 completed hours and the 24-hour price range. Normalize by training means and population standard deviations only. A constant feature becomes zero. Fit ridge regression to net additional USDT, with an unpenalized intercept and fixed unit penalty per coefficient on the mean squared error. No search over features, thresholds or hyperparameters. Require six finalized labeled opportunities per arm before fitting. With insufficient data, record abstention.
- Grant only when predicted incremental net is positive. Archive decision and score with the fitted model and its sample count. Missing features skip the additional tranche. Reuse the baseline's add eligibility, risk checks and common fixed sizes. Check gated accounts' exposure limit independently.
- Report all five accounts, net paper PnL, marked drawdown, realized and open contributions, adds approved/declined, and starter-versus-add PnL. Report net without the two best completed episodes. Test already-frozen weights at double execution costs if the paired stress baseline supplies its own ledger. Results are modeled paper results, with no change to any running account.

## 2025 holdout result

Both models were fitted to verified 2024 additional tranches: 25 pullbacks and 30 winner adds. The chronological test included 110 closed episodes. The final marked equity and realized balance agree in all accounts. Drawdown uses the baseline's hourly liquidation marks.

| Policy | Approvals/test opportunities | Net USDT | Increment from adds (USDT) | Max drawdown | Net with double costs (USDT) |
| --- | ---: | ---: | ---: | ---: | ---: |
| Single entry | — | −81.65 | 0.00 | 8.39% | −158.23 |
| Pullback rule | 20/20 | −67.95 | −1.64 | 6.97% | −105.19 |
| Pullback with model | 13/20 | −67.91 | −1.60 | 7.25% | −104.29 |
| Winner add rule | 28/28 | −63.17 | +3.14 | 7.14% | −108.14 |
| Winner add with model | 0/28 | −66.31 | 0.00 | 6.63% | −101.27 |

In all four staged-entry accounts the common starter contributed −66.31 USDT at standard costs. The pullback gate improved net by 0.04 USDT while increasing drawdown by 0.28 percentage points. The winner gate declined every fill and forfeited the rule's 3.14 USDT marginal gain. In the doubled-cost replay the new opportunities number 22 and 29 respectively because baseline sizes and modeled executions are recomputed. Frozen models approved 15 and 0. No deployment.

### Reproduce

Download the [baseline episode marks](https://github.com/Achi1984/meridian/actions/runs/48525901454/artifacts/16395266132), or regenerate them using the [pinned candle/funding input](https://github.com/Achi1984/meridian/actions/runs/48525574607/artifacts/16395370838) and the [three-arm baseline](https://github.com/Achi1984/meridian/pull/2049). The committed [decision receipt](btc-dca-add-approval-2025.json) includes the fitted parameters, input hashes, both cost scenarios, matched control checks and per-opportunity scores. Run:

```bash
python scripts/research/btc_dca_add_approval.py --compact btc-dca-report.json replay.json
cmp replay.json research/btc-dca-add-approval-2025.json
(cd scripts/research && python -m unittest test_btc_dca_add_approval)
```
