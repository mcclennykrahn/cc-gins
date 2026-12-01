# DETECTION v3: one-shot confirmation on brand-new seeds. Result: **FAIL**

This stage was pre-registered in a1c97d2 before any run. The protocol and the frozen config were
committed before any run. One harness fix followed in 8d286d1: the first launch crashed while
submitting work to the process pool (a pickling error), before any simulation finished or any
result was seen. Nothing else changed.

The run used committed code at 8d286d1 with a clean ccgins tree.
- Command: `PYTHONPATH=. python results/cc_scheme_audit/detection_v3/evaluate.py --workers 7`.
- Frozen config: the v2 candidate `guard_nhc_colored_armed`, with colored GNSS, guard_forward=nhc,
  monitor_arm_s=30, k=6 and h=100. It is asserted equal to `frozen_config.json`.
- Criteria: v08_criteria DETECTION. On the new seeds there must be 0 clean alarms, 0 pre-attack
  alarms and 0 misses at every ramp rate. Validation seeds 500-503 must also pass.

| split | clean alarms | exposure | pre-attack alarms | detected 0.2 / 0.5 / 1.0 m/s | median delay s (min-max) |
|---|---|---|---|---|---|
| validation 500-503 (not new evidence) | 0/4 | 2400 s | 0 | 4/4, 4/4, 4/4 | 61.5 (31-80) / 21.0 (14-32) / 9.5 (7-11) |
| **test 998501-998530 (new)** | **1/30** | 18000 s | 0 | 30/30, 30/30, 30/30 | 49 (26-156) / 15 (12-59) / 9 (7-14) |

There was one clean false alarm: seed 998520, at 461 s, on a run with no attack. Under the
pre-stated criterion that single alarm means **DETECTION v3 FAIL**. confirmed_v08 is not changed
and stays false.

No config, threshold or criterion was changed after seeing this result. Any further fix would need a
new protocol (v4) on new seeds.

Descriptive only, not a criterion: 1 clean alarm in 30 runs is consistent with the v2 H0 finding
that the statistic is still over-dispersed (P(q > χ²₃ .99) = 0.018 rather than 0.01). With k=6 and
h=100, a residual false-alarm rate of a few percent per 600 s run is plausible. Every attack was
detected, with no pre-attack alarms.
