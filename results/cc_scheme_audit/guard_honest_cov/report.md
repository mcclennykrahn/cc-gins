# Honest guard covariance without freezing the monitor (experimental, development seeds only)

Not for main, not a DETECTION v4, confirmed_v08 untouched (false). Own self-review, no independent reviewer.
Seeds: only already-used dev seeds 997101-997124 and 998520. Protocol: `protocol.json` (+ amendment_1), committed before evaluation; parameters frozen in `selected.json` / `variants.json` (commit 74d65c7) before `evaluate.py` was run.

## Calibration (13 calibration seeds, clean, B joint 9-dim right-invariant NEES at GNSS epochs t>=30 s; nominal: mean 9, >21.67 1%, >27.88 0.1%)
| design | result |
|---|---|
| base | mean 8.52, p99 23.6, 1.76% > 21.67, 0.26% > 27.88 (slightly overconfident tail) |
| a  rot+vel congruence inflation (pos untouched) | WORSE: p99 22.9 at c=1.5, 25-62 for c>=2. Mis-specified (breaks vel-pos correlation; not a Loewner increase). No value passes |
| c  additive reseed vel variance | best p99 21.9; no value (<=0.5 m/s) passes |
| b  pitch->accel Q (existing flag) | passes from 0.1 deg (p99 20.5); selected 0.1 |
| a2 P'=c*P on whole nav 9x9 block (amendment) | passes at c=2 (p99 20.4, mean 6.3); selected 2 |

## Evaluation of frozen variants (no re-selection)
Clean false alarms (holdout n=12 / all 25) and attack misses / delay median(max) in s, attacks from 300 s, 24 seeds (holdout 11):

| variant | clean FA holdout | clean FA all25 | 0.2 m/s miss, delay all24 | 0.5 m/s | 1.0 m/s |
|---|---|---|---|---|---|
| base | 1 (998520) | 2 (997121, 998520) | 0, 53 (118) | 0, 16 (74) | 0, 8 (13) |
| b 0.1 deg | 1 | 2 | 0, 57.5 (119) | 0, 16 (74) | 0, 8 (14) |
| a2 c=2 | 0 | 1 (997121 @463 s) | 0, 65.5 (214) | 0, 17.5 (76) | 0, 9 (15) |
| a2 c=2 + b 0.1 | 0 | 1 (997121 @472 s) | 0, 69 (215) | 0, 17.5 (76) | 0, 9 (15) |
| EXPLORATORY b 0.2 | 0 | 1 (997121) | 0, 58 (123) | 0, 16.5 (74) | 0, 8 (14) |
| EXPLORATORY b 0.4 | 0 | 0 | 0, 82 (277) | 0, 17 (74) | 0, 9 (16) |

No pre-attack alarms and no misses in any attack run. Holdout-only numbers are in `summary.txt`.
Reading: the rule-selected b (0.1 deg) is too weak (same 2 false alarms, as before). The honest-covariance a2 (c=2) removes the holdout false alarm and one of two overall, at the cost of ~12 s median / +96 s worst-case delay at 0.2 m/s, +1 s at 0.5 and 1.0. The only zero-false-alarm point is exploratory b=0.4 deg (0 of 25), but it was not selected by the pre-registered rule and costs 0.2 m/s median delay 82 s (max 277 s).
Caveats: all 25 seeds were seen in earlier diagnosis (997121 and 998520 are the failure seeds), so this is a development comparison, not evidence; the selected b=0.1 and a2=2 were each calibrated using NEES only, and the leftover 997121 alarm shows NEES-honesty alone is not enough.
Tests: full suite 725 passed (pytest.txt). Defaults bit-identical (tests).
