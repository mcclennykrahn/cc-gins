# Self-review + re-review: heading_bias_state

## Self-review
- **Default behaviour:** `enable_heading_bias` is called only when `heading.bias_state`.
  - When off, the filter state dimension is unchanged.
  - The augmentation order is colored GNSS (3), then wheel scale (1), then heading bias (1). This is tested.
- **Jacobian:** the heading model's bias column is +1 (residual z - yaw - b). Tested.
- **filter_sigma:** with the bias state on, filter_sigma is the white sigma alone. With it off, it is
  hypot(white, bias), as before. This avoids double counting.
- **Protocol:** registered and frozen (75878f0) before the first run.
  - Fresh seeds 996201-996240 were never used.
  - Reused seeds are labelled as such.
- **Full suite:** recorded in pytest.txt.

## Re-review findings and resolutions
1. **Minimum per-seed coverage got worse** (0.21 → 0.19). It is driven by 996220, which is already
   bad in the baseline. This is disclosed and not hidden by the mean.
2. **The prior equals the truth-generating sigma**, which is favourable. This is stated in Limits.
3. **The criteria compare means over 40 seeds**, and the per-seed win counts are given.

Outcome: PASS (self-review and re-review). No independent reviewer.
