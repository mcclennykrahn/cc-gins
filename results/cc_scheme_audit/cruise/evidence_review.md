# Independent evidence review — PASS after citation correction

Candidate scheme_cruise_1796042788479564376. Bounded scenario-fairness evidence reviewed; no production improvement or whole-audit completion claim accepted.

Verified independently:
- Baseline and after full budget JSON dictionaries are exactly equal; all three signed CSV files are byte-identical for seeds900/174001/174002.
- All21 baseline segment-table rows match retained JSON within displayed precision. All42 control segment-table rows match controls/metrics.json within displayed precision.
- Recomputed all six complete segment-budget dictionaries from retained signed NPZ histories; exact equality with recorded control budgets.
- Independently executed the new main entry path for seed900 at both speeds. Full result rows and every signed trace/covariance array exactly reproduce saved evidence. This also confirms the default Earth-model crash is fixed beyond the focused helper test.
- Seed900 available/30s/60s H RMS .886598/1.488475/11.016203m, long-gap98.462% SSE;17400120m/s60s H RMS45.142680m and terminal98.678820m match evidence. Terminal available aggregation is explicitly separated from steady-state intervals.

One initial citation finding was corrected before PASS: speed-dependent sample-standard-deviation addition is ccgins/sim.py:213–214, not211–212. Verified correction in identical repository and artifact reports. Mechanization, frame, bias/noise, filter, GNSS, outage/timing and constraint citations were checked against current source; no further blocking citation finding.

The report discloses that controls use ideal zero lateral/vertical velocity (exact NHC), identity attitude, different acceleration durations and speed-dependent vibration; original-scenario comparisons also change maneuver observability. Common random seeds are paired draws, not independent samples across speeds. It makes no unique mechanism attribution, population reliability claim, accuracy promotion, RTS claim, DETECTION pass or V0.8 claim. Development screens are explicitly goals, with observed misses retained.

Initial independent code review FAIL and subsequent PASS remain preserved in the separate code review. Focused revised tests independently passed8/8. The observed initial full regression file records600 passed in303.79s; parent reports a later final regression including the additional config-path test is underway. This evidence review does not independently certify that pending final regression.

Residual operational startup, joint covariance, matched maneuver/speed field-tail validation and DETECTION work are honestly open. PASS applies to this bounded diagnostic evidence only.
