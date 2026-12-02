# Exploratory sensitivity: a2 (c=2) with leak Q 0.2/0.3/0.4 deg, and leak 0.3 deg alone

Not a re-selection, not for main, not a DETECTION v4, confirmed_v08 untouched (false).
Registered before the runs in `protocol_sens.json` (commit 91997f9). Same already-used dev seeds as the frozen evaluation (997101-997124, 998520). Attacks from 300 s, 24 seeds. No 998501-530, no 998701+. Own self-review.

Previous frozen / already-run rows are included only for comparison (base, rule-selected a2 and b 0.1, earlier exploratory b 0.2 / 0.4). New runs are marked EXPL.

## Combined table (clean false alarms; attack delay median (max) in seconds; misses)

| variant | role | FA holdout 12 | FA all 25 | 0.2 m/s all24 | 0.5 | 1.0 |
|---|---|---|---|---|---|---|
| base | frozen baseline | 1 (998520) | 2 (997121@447, 998520@461) | 0 miss, 53 (118) | 0, 16 (74) | 0, 8 (13) |
| a2 c=2 | rule-selected | 0 | 1 (997121@463) | 0, 65.5 (214) | 0, 17.5 (76) | 0, 9 (15) |
| b 0.1 deg | rule-selected | 1 | 2 | 0, 57.5 (119) | 0, 16 (74) | 0, 8 (14) |
| a2+b 0.1 | frozen combo | 0 | 1 (997121@472) | 0, 69 (215) | 0, 17.5 (76) | 0, 9 (15) |
| EXPL b 0.2 | earlier scan | 0 | 1 (997121@465) | 0, 58 (123) | 0, 16.5 (74) | 0, 8 (14) |
| EXPL b 0.3 | this scan | 0 | 0 | 0, 62 (277) | 0, 17 (74) | 0, 8 (15) |
| EXPL b 0.4 | earlier scan | 0 | 0 | 0, 82 (277) | 0, 17 (74) | 0, 9 (16) |
| EXPL a2+b 0.2 | this scan | 0 | 0 | 0, 84.5 (257) | 0, 18 (76) | 0, 9 (16) |
| EXPL a2+b 0.3 | this scan | 0 | 0 | **2 misses** (997106, 997108), 78.5 (222) among detections | 0, 19 (76) | 0, 9 (17) |
| EXPL a2+b 0.4 | this scan | 0 | 0 | **2 misses** (same two seeds), 81 (222) | 0, 19 (76) | 0, 10 (19) |

No pre-attack alarms in any attack run. The 277 s max on b 0.3 and b 0.4 is seed 997106 (alarm at 577 s, 23 s before the run ends). a2+b 0.2's 257 s max is 997108 (the same seed that is missed once the leak goes to 0.3 with a2).

Holdout-only attack delays (11 seeds, no 998520) for the new rows: a2+b 0.2 = 87 / 17 / 9; a2+b 0.3 = 88 / 17 / 9 (0 misses on the holdout); a2+b 0.4 = 91 / 17 / 9 (0 misses on the holdout); b 0.3 = 80 / 16 / 8. The two 0.2 m/s misses are calibration-split seeds 997106 and 997108, not holdout.

## 997121 under a2 at 463 s, compared with 998520

Same family of mechanism, not a copy of 998520.

**Shared chain.** B is reseeded from a mildly-to-moderately inconsistent A. A subsequent (or ongoing) longitudinal acceleration grows the along-track velocity error through the pitch→gravity leak. B's covariance still understates the growth, q stays above the CUSUM drift k=6, and the statistic walks to h=100.

**Where they differ.**

| | 998520 (a2 clears the FA) | 997121 (a2 only delays 447→463 s) |
|---|---|---|
| Last reseed before the climb | 390 s, straight 13.2 m/s cruise | 420 s, *during* the start of a 1.5 m/s² accel (speed 2.1 m/s), just after a ~10 s stop |
| A's state at that reseed | dv_along +0.304 m/s, vel NEES 10.63, att NEES 11.86, pitch −0.15°, GNSS NIS 0.15 (A has already followed the burst) | dv_along −0.145 m/s, vel NEES 6.25, att NEES 7.30, pitch +0.06°, GNSS NIS 1.61 (only moderately off) |
| GNSS in the 8–10 s before reseed | Tight same-sign along-track burst, values about +3.2, +2.9, …, +3.3 m; max horiz 4.54 m (run maximum) | Mixed signs; max \|along\| 1.98 m, max horiz 2.57 m. A cluster of positive errors at 414–420 s (0.73, 1.35, 0.59, −0.15, 1.68, 1.98, 0.75) is milder and messier |
| After the speed change | Error peaks at ~0.95 m/s / t=403, then *collapses* toward 0 by 408–410 s (NHC helps, previously shown) | Error *keeps growing after* the accel ends at 431 s, peaks at −0.76 m/s / t=443, and stays around −0.6 to −0.76 m/s until the next deceleration at 455 s. No 998520-style collapse |
| CUSUM under a2 | q is lower (peak q/3 7.06→ still high at 396 s, but then falls). g only reaches 18 at the 403 s peak, returns to 0 by 408 s, later reseeds succeed, no alarm | q is lower than base (peak q/3 5.05 vs 7.10) so g climbs more slowly (45 vs 107 at 447 s), but q/3 stays 4–6 for ~30 s, so g never returns below the reseed threshold (g=58.7 at 450 s) and hits 100 at 463 s |

A itself also goes inconsistent on 997121 after this accel (vel NEES 19.6 at 434 s, dv −0.36 m/s), then recovers; B does not. So a2, which only inflates the copied covariance at reseed, is enough to let 998520's CUSUM reset after the collapse, and not enough when 997121's residual stays large.

## Reading (exploratory, dev seeds only)

- Stacking a2 (c=2) with leak ≥ 0.3° starts missing the 0.2 m/s ramps (2/24). Do not take those combinations forward.
- The cheapest zero-false-alarm / zero-miss point in this scan is **exploratory b = 0.3°** (median 0.2 m/s delay 62 s vs base 53 s), at the cost of a 277 s tail on 997106. Exploratory b = 0.4° and a2+b 0.2° also have 0/25 FA and 0 misses, but slower medians (82 and 84.5 s) and still a ~260–277 s tail.
- The rule-selected a2 (c=2) still leaves the 997121 false alarm, for the reason above. Honesty at reseed does not fix a residual that never collapses.
- All 25 seeds were seen in earlier diagnosis. This is a development comparison, not evidence on unused seeds.
