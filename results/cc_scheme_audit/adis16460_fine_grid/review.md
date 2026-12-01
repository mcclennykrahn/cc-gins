# Self-review + re-review: adis16460_fine_grid

## Self-review
- **Pre-registration:** the protocol was written before the run, with new offsets and a
  new gap.
- **Selection:** made inside the registered grid {2..4}. The run also produced m=1 rows as
  the datasheet reference. m=1 train cov95 was 0.848, so it could not have been selected.
- **Script change:** `calibrate_real_imu_noise.py` gained `--grid`, `--firsts` and `--gap`.
  The defaults reproduce the earlier run exactly (same job tuples, gap 60), and the
  existing unit tests pass.

## Re-review findings and resolutions
1. **The script printed `selected m` over the full run grid including 1.** It matches the
   registered selection here (3.0 / 3.5) because m=1 failed. Noted.
2. **Whether to update `XFIT_Q_SCALE` to 3.** Not done, because the folds disagree.
   Reported as a recommendation range.

Outcome: PASS (self-review and re-review). No independent reviewer.
