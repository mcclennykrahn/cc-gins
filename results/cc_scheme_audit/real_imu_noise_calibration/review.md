# Self-review + re-review: real_imu_noise_calibration

## Self-review
- **Selection separation:** `select()` sees only half=='train' rows. The test table uses the
  per-fold selected m. The sensitivity table is labelled "not used for selection".
- **Mount/NHC calibration:** reused from `field_outage_tails.calib_job`. It is truth-free
  and uses the train half, for both halves.
- **Scaling:** variance x m means sigma x sqrt(m) on all six noise fields. The real specs
  have zero vibration terms (asserted in the test). The `NoiseParams` densities scale by
  exactly sqrt(m) (tested).
- **`filter_spec(name)` default:** bit-identical (k=1.0). `q_scale` is validated.
- **Tests:** `tests/test_calibrate_real_imu_noise.py` (3). Full suite: 709 passed.
- **Box replacement:** the run used the rebuilt pinned venv. All numbers come from one
  completed run, whose JSON is committed.

## Re-review findings and resolutions
1. **m=4 is over-conservative on test.** Kept as the frozen rule result. m=2 is shown as
   sensitivity, and the overshoot is stated in the report.
2. **The ICM20602 entry in `XFIT_Q_SCALE` could suggest it is fixed.** The report states
   that cov95 is unchanged (0.93) and the tail is non-Gaussian. m=2 is listed only because
   the rule selected it in both folds.
3. **The ADIS16465 folds disagree.** It was excluded from `XFIT_Q_SCALE`.

Outcome: PASS (self-review and re-review). No independent reviewer.
