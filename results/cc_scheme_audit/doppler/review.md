# Independent review — optional synthetic antenna Doppler diagnostic

Verdict: PASS for this bounded diagnostic; no production accuracy promotion or whole-scheme completion is approved.

Reviewer independently read scripts/audit_doppler.py, tests/test_audit_doppler.py, pipeline GNSS timing/validity/logging and InEKF measurement injection conventions. No new production bug found.

- The antenna velocity v + R*((gyro-bg) cross lever) has correct lever sign and body/navigation frames. Its right-invariant H is [-skew(h), I, 0, R*skew(lever), 0], with zero colored-position columns. Independent finite-difference injection test includes colored states.
- GNSS position hook runs at the posterior epoch k+1 after propagation, before posterior logging, and uses same-epoch angular-rate sample. This simulator's discrete instantaneous-rate convention is preserved. Added velocity is after the position update, on valid fixes only; no outage or future terminal fix enters earlier estimates. No differentiation of noisy positions is disguised as independent velocity data.
- Truth is used in receiver simulation and post-run diagnostics, not the navigation measurement function. Native IMU/position observations and synthetic warm start are common to both arms. Independent sensor RNG is disjoint from simulator noise streams.
- Synthetic receiver noise is an added-sensor assumption: independent white 0.1m/s per axis, with none during outages. Actual receiver Doppler covariance, position correlation, multipath/clock behavior, antenna mounting and field performance remain unvalidated. This is not the original sensor scenario.
- Measurement covariance omits angular-rate sample noise transmitted through the lever arm and the shared sample's correlation with subsequent propagation. This approximation is explicitly declared. Independently measured gyro lever 3D RMS is 0.002134/0.002334/0.002244m/s on seeds900/999301/999302, versus independent receiver 3D RMS scale sqrt(3)*0.1m/s; largest observed norms are 0.004590/0.005302/0.004187m/s. Small here, but no exact joint uncertainty calibration claim is supported.
- Added outage-entry velocity/bias errors and sigmas use exact logged outage-entry epochs and truth only after navigation. Marginal body bias sigma indices12:15 remain correct with colored auxiliary states; these diagnostics do not affect updates.

Independent verification script reviews/verify_independent.py reconstructs H and V RMS for overall, available,30s,60s segments directly from each saved signed-error NPZ, compares all three native segment dictionaries exactly to separate baseline/budget.json, checks every added update equals valid GNSS epochs and none fall inside either outage, and quantifies omitted lever noise. Verification PASS for all six arms (reviews/verification.json). Re-run after final artifact refresh before delivery if artifacts change.

Independent focused regression: `python -m pytest tests/test_audit_doppler.py tests/test_filters.py -q`: **11 passed in22.56s**. Full-suite result is parent-owned; this review does not invent its completion.

Review scope excludes proving complete filter equations, validating a real receiver, raising DETECTION, or declaring V0.8. Leave confirmed_v08=false and DETECTION FAIL. If the frozen held-out criterion fails, record NOT_PROMOTED without choosing another noise scale from these outcomes.

Final refreshed artifacts re-reviewed: all six rows now contain exact-entry diagnostics. Independent verifier re-run PASS against the final six-row JSON and refreshed NPZ files; all native baseline dictionaries still match exactly. Verdict remains PASS for the bounded diagnostic.

Final report review: read repo `results/cc_scheme_audit/doppler/report.md` after six-arm refresh. The baseline decomposition, seed-dependent dominance, added-sensor distinction, modest bias-sigma changes, nonuniform state-error changes, unchanged production defaults and MID_AUDIT/DETECTION limitations are stated accurately. Both frozen held-out H60 comparisons improve; the report appropriately limits this to further synthetic sensor investigation. Planning target exceedance is explicitly acknowledged. No report correction required. This PASS does not promote the sensor scenario.

Parent-run full regression: 756 passed in 647.14s (0:10:47); final focused2 passed in2.63s. No production changes.
