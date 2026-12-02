# Independent bounded review — Doppler correlation

Candidate doppler_correlation_1796226884791926992. Reviewer: independent child agent; no implementation edits. Code verdict PASS for fixed example-sim synthetic sensitivity study. Evidence verification in progress until all 12 arms are available. No production/default or whole-scheme acceptance verdict.

Reviewed scripts/audit_doppler_correlation.py and tests/test_audit_doppler_correlation.py plus reused audit_doppler sensor model and update hook. No blocking implementation defect found. Stationary startup sigma is correct, elapsed-time GM variance is sigma²(1-exp(-2dt/tau)), and GM evolves through unavailable epochs. Receiver noise RNG is separate from white velocity, position and IMU noise. All trial arms retain the same original inputs. Colored arms share identical observations. Marginal R adds white and stationary colored variances, intentionally without modeling temporal correlation; it must not be described as calibrated or optimal.

Independent regression: 7 passed in 2.72s (new GM tests plus existing Doppler Jacobian and availability tests). Additional independent probes PASS: lag covariances at .01/1/60/10000s over 10000 receiver draws, time-shift invariance, zero-sigma response. Seed900 saved-trace arithmetic and native parity verified initially; final evidence audit to follow.

Limits: adverse synthetic error model is not measured receiver behavior; only one sensor-noise realization per navigation seed. No measured position/velocity error correlation, gyro lever correction noise, or actual Doppler availability model. A white marginal-R inflation does not account for temporal correlation. Native scenario retains synthetic truth-perturbed startup. No base-sensor accuracy improvement, deployable startup, coverage guarantee, DETECTION PASS or V0.8 claim follows from this review.

## Final numerical evidence review

All 12 arms completed. Independent saved-trace arithmetic PASS for H/V available, each outage and overall; native segment dictionaries exactly match fresh before/budget.json on 900/999401/999402. Covariances finite/SPD; independently reconstructed overall horizontal ANEES/dim and 95% coverage match JSON. All added sensor update timestamps exactly match valid position epochs; none fall within either outage. Saved GM noise is identical across all arms of a seed.

Long-gap H RMSE native / white / colored-naive / colored-marginal m:
- 900: 11.057185 / 9.584407 / 7.478400 / 9.510852.
- 999401: 2.709376 / 6.595425 / 9.572547 / 8.666243.
- 999402: 3.913631 / 2.740577 / 3.090939 / 1.830657.

The held-out native comparison criterion fails on999401 for both colored arms, so CLOSED_UNPROMOTED is warranted. White also regresses999401: failure cannot be attributed entirely to correlation. Colored-vs-white changes are mixed across seeds/weighting and are descriptive sensitivity, not a population effect estimate.

Final bounded verdict PASS for code and measured trial evidence. Draft report's baseline, units, synthetic limitations, whole-scheme MID_AUDIT and no-production-change scope are consistent with inspected evidence. Report should retain the white-arm caveat above. Full regression and final delivery metadata are owned by parent; reviewer does not certify uncompleted regression. No new production bug established. DETECTION remains FAIL, confirmed_v08=false.

Final report reviewed after 12-arm tables were appended: all 12 H95/ANEES table rows exactly match JSON after stated rounding; ANEES is correctly per dimension. White regression caveat is now included. Final report verdict PASS for bounded scope, subject to parent's complete regression before commit/push.

Parent full regression completed: 761 passed in393.36s (0:06:33). git diff --check PASS.
