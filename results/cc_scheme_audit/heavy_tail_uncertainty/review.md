# Self-review + re-review: heavy_tail_uncertainty

## Self-review
- **Train/test separation:** the fit uses only half=='train' rows of the same fold.
  Scoring uses that fold's test rows, and folds are weighted by n.
- **Likelihood:** the d2 densities are proper. F(2,ν) scaled by 2c for the t model and
  chi2_2 scaled by c for the Gaussians, both with the Jacobian term, so logp values are
  comparable.
- **Bounds:** ν is bounded to [1, 1000] and c to [1e-3, 1e3]. Non-finite nll maps to +inf.
- **Tests (2):**
  - Synthetic t (c=0.5, ν=4) is recovered within 15 % / 30 %.
  - The chi2 limit is recovered.
  - Coverage on 20k synthetic samples is within 0.01.

## Re-review findings and resolutions
1. **The first run had broken t fits.** Fixed by the bounds and disclosed in the report.
   The numbers come from the rerun.
2. **"t improves ICM" could be over-read.** The report states that cov95 at 60 s is
   unchanged, and names the divergence outages with their sizes.

Outcome: PASS (self-review and re-review). No independent reviewer.
