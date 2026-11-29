# Independent code review: scheme_drift_prior

Verdict: PASS (bounded analytical diagnostic only; whole-scheme audit remains incomplete).

Reviewed working-tree diff against parent 25ba05c296a19c9bcc80d02cd91175155e2f9716: scripts/audit_drift_prior.py, scripts/audit_scheme.py, tests/test_drift_prior_audit.py. Reviewer did not author or modify repository code.

Mathematics independently checked: one-axis continuous endpoint acceleration-white variance is qa² T³/3; gyro-white gravity-coupled variance is g² qg² T⁵/20. Accelerometer bias-driving noise has T⁵/20 variance; gyro bias-driving noise has g² T⁷/252 variance. Turn-on constant acceleration/gyro biases integrate to ba T²/2 and g bg T³/6. Two independent equal horizontal axes give radial endpoint RMS sqrt(2 sum variances). These are endpoint ensemble scales, not trajectory RMSE. All expressions in scripts/audit_drift_prior.py:26-38 agree.

Units and noise checked against ccgins/sim.py:51-63,204-215: gyro turn-on deg/h converts with DEG/3600; accelerometer mg with .001*9.81; ARW/VRW divide by60; gyro bias RW divides by3600 and60. Simulator adds base/vibration sample standard deviations before drawing one normal sample. New qa/qg correctly preserve their cross term by adding densities after multiplying vibration sample standard deviation by sqrt(dt), rather than taking a quadrature sum.

Scope is explicitly limited in scripts/audit_drift_prior.py:8-15: zero navigation error, flat constant-speed approximation, no pre-entry random-walk accumulation, no maneuvers or yaw/speed coupling, unestimated turn-on priors rather than aided posterior biases. At-mean-speed uses truth only in offline reporting and is never fed to online filter updates. audit_scheme.py adds output after run and pure-INS metrics; filter inputs, scoring, and logged estimates are unchanged. Truncated/empty outages use actual propagated durations and skip zero-step intervals.

Validation: /tmp/ccgins-accuracy-venv/bin/python -m pytest tests/test_drift_prior_audit.py tests/test_scheme_audit.py -q -> 51 passed in 3.28s. Tests independently integrate impulse-response kernels for both requested durations, verify units and variance aggregation, reject nonfinite/nonpositive domains, and cover zero-noise output.

No blocking issues found. This review does not certify the eventual narrative report, held-out measurements or complete regression (still parent responsibilities). The fixed g=9.81 is appropriate to the explicitly flat default-simulator prior; do not present it as a general geodetic/Earth-rate prediction or a 60 s online accuracy guarantee.
