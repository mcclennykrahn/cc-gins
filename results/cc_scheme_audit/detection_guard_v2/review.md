# Self-review + re-review: detection_guard (v1) / detection_guard_v2

## Self-review
- **Code:** two opt-in Config fields, `guard_forward` ('shared' | 'nhc') and `monitor_arm_s`
  (>= 0, finite). Both are validated in `run()`. Defaults are bit-identical to the old
  behaviour (the full suite passes unchanged). The stream engine already rejects monitoring,
  so there is no batch/stream parity gap.
- **`guard_forward='nhc'`, hybrid branch:** B drops channel 0 from A's `sel`. It keeps
  lateral/vertical NHC with the same variances.
- **`guard_forward='nhc'`, learned_vel/learned_nhc branch:** B gets fixed NHC on (1, 2),
  which is the same form as the existing reference fallback.
- **Wasted compute:** the guard MotionNet prediction is still computed when unused. It is
  harmless and noted.
- **`monitor_arm_s`:** q is computed and logged, and `cus.step` is skipped while
  t - start_time < monitor_arm_s. g therefore stays 0, so no alarm, no exclusion, and the
  first reseed at 30 s is allowed.
- **Tests:** `tests/test_guard_forward.py` (4 tests).
  - The default and invalid values.
  - For hybrid and learned_vel, A's navigation is bit-identical without alarm while the
    guard statistic differs.
  - Arming holds g at 0 while q is unchanged.
- **Protocol:**
  - Each protocol.json was written before its runs.
  - The evaluators refuse to overwrite selection/metrics.
  - Validation and test seeds are disjoint. The fresh split 996011-996030 was not used
    anywhere before.
  - The scenario and attack code are untouched.
  - The H0 diagnosis looked only at 500-503 before v1 selection. Seed 902 was inspected
    only after the v1 test, and that is disclosed as contamination of 900-909 for v2.
- **Environment:** the box was replaced mid-run, so the venv was rebuilt from the pinned
  versions (torch 2.15.0+cpu, numpy 2.5.5, scipy 1.18.1) at /workspace/venvs/ccgins. The
  stage-2 H0 trace was reproduced to the printed digits before rerunning, and the
  interrupted v1 selection was rerun from scratch.

## Re-review findings and resolutions
1. **"Is the arming value tuned?"** No. It is fixed at the existing warm-up constant
   (30 s), and validation results with and without arming are identical.
2. **"Does arming hide attacks?"** Only attacks before 30 s. The stage-2 attack starts at
   300 s. This is reported as a limitation.
3. **"Does the gate pass by the letter of the criteria?"** Not cleanly. See report section
   5: the gate is PASS under the re-registered v2 protocol, with 900-909 contaminated and a
   fresh 20-seed split as the clean evidence. I did not set confirmed_v08.
4. **"Are the diagnostic scripts reproducible?"** Yes. The hard-coded output paths were
   replaced by $OUT, and the scripts were added under scripts/diagnose_detection_*.py.

Outcome: PASS (self-review and re-review). No cross-model review is available.
