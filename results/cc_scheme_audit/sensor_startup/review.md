# Review: sensor_startup (self-review + re-review, Grok Bot direct development)

No independent second AI reviewed this stage. Both passes are the author's own.

## Self-review (pass 1) — findings and fixes
1. The velocity/position covariance test failed at first. The cause was a sign error in the
   test: it used log(R_hat R^T) where it should use log(R R_hat^T). Once the test used
   right-invariant errors (the filter's convention), all residuals were within 3 sigma. Speed
   errors across 10 dev seeds were checked against the regression sigma (about 0.27 m/s) and
   are consistent with it; no bias was found.
2. The steady-moving leveling fallback never fired on any sliced moving start (0/33). The
   half-window speed test was dominated by GNSS noise, and the |gyro| norm sum accumulated
   noise and oscillation. Rewritten with a quadratic GNSS acceleration bound (estimate plus
   1 sigma < 0.3 m/s^2), the net integrated rotation, and an a/g term in the tilt sigma. It
   now levels moving starts with tilt inside 3 sigma (new test, seed 180001) and refuses
   seed 900's stream (new refusal test).
## Re-review (pass 2) — findings and fixes
3. A `p0_bias` with sensor startup was only rejected when the startup was accepted. It is
   now validated before startup.
4. The attitude chain was indexed as `chain[k - k_anchor]`. If the static prefix was short,
   the course window could start before the anchor, and a negative index would silently wrap
   to the end of the chain. The chain is now built from sample 0 and re-based at the anchor.
   The evidence was regenerated: max |delta rmse| is 4e-12 m.
5. Checked and found correct:
   - Truth isolation: the test sets truth R/v/p/gyro/accel to NaN and requires bit-identical
     output.
   - Refused runs return an empty log with a stated reason.
   - The loop starts at k_start, and the fix used for the start is not re-assimilated.
   - Warmup uses the new start time.
   - `StreamingNavigator.from_truth` rejects sensor mode.
   - The default stays warm, so the existing 685 tests are unchanged.
6. Known limits, documented and not fixed:
   - When an Earth rate is configured, the gyro chain does not remove it (about 15 deg/h).
     Coarse only.
   - The 1 deg slip allowance is a modelling assumption.
   - Velocity and yaw are initialised uncorrelated in invariant coordinates.
   - NEES/3 is about 1.77 (overconfident), the same as warm.
## Outcome
PASS on re-review: full suite 692 passed, 2 skipped (pytest.txt). The held-out numbers come
from the frozen design. No V0.8 claim is made; DETECTION is unchanged.
