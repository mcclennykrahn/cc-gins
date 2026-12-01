# ADIS16460 noise multiplier: finer pre-registered grid on new outage layouts

Protocol: `protocol.json`, written before the run. Runs: `runs.json` (from
`scripts/calibrate_real_imu_noise.py --imus ADIS16460 --grid 1 2 2.5 3 3.5 4 --firsts 65 95
125 155 --gap 75`).

**New layout.** First-outage offsets are 65/95/125/155 s (previously 50/80/110/140) with 75
s of RTK between outages (previously 60 s). Durations are 30 s and 60 s, with 52 + 40 test
outages.

**Selection.** The registered grid is {2, 2.5, 3, 3.5, 4}. The rule is the same as before:
the smallest m with train-half pooled cov95 >= 0.95. Fold A picked **3.0** (train cov95
0.978); fold B picked **3.5** (0.957). m=2 and 2.5 failed in both folds (0.913 / 0.935).

## Test halves (median / p90 end error in m, cov95, mean NEES/2)

| | 30 s (n=52) | 60 s (n=40) | pooled (n=92) |
|---|---|---|---|
| datasheet m=1 | 1.98 / 4.63, 0.81, 2.33 | 3.76 / 13.35, 0.90, 1.50 | 2.54 / 7.85, 0.85, 1.97 |
| selected (3.0 / 3.5) | 1.57 / 3.89, 0.94, 0.84 | 3.15 / 10.31, 0.97, 0.70 | 2.09 / 6.88, 0.96, 0.78 |
| previous m=4 | 1.54 / 3.80, 0.96, 0.72 | 3.10 / 10.30, 0.97, 0.62 | 1.99 / 6.82, 0.97, 0.68 |

Sensitivity (not used for selection), 60 s NEES/2 by m: 2 → 0.93, 2.5 → 0.81, 3 → 0.73,
3.5 → 0.66, 4 → 0.62.

**Reading.**
- **Where the multiplier lies.** On new layouts the cov95 rule lands at m = 3-3.5, inside
  the 2-4 bracket from the first calibration. The datasheet variances are about 3x too
  small for this unit and installation.
- **m=4 is still valid.** It is only slightly more conservative than 3-3.5 (pooled cov95
  0.97 vs 0.96, NEES/2 0.68 vs 0.78). Accuracy is the same within noise.
- **The cov95 rule and the mean-NEES criterion disagree.** Mean NEES/2 = 1 would point to
  m ≈ 2. That cell has 60 s cov95 0.93, below the rule. The ">= 0.95 coverage" rule is
  deliberately protective against tails, so it trades mean calibration (NEES/2 0.7-0.8)
  for coverage.
- **`XFIT_Q_SCALE` is not changed.** The folds disagree (3.0 / 3.5). Under the earlier
  "both folds agree" convention, neither 3 nor 3.5 qualifies, and 4 remains a valid
  conservative choice.

**Limits:**
- Same single drive; the new layouts reuse the same data in different windows, so this is
  not independent data.
- Two folds.
- n = 40-52 per test cell.
