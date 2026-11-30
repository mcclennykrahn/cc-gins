# Independent code review — FAIL (initial)

Candidate: scheme_cruise_1796042788479564376. Reviewed scripts/audit_cruise.py and tests/test_cruise_audit.py independently of implementation. No production estimator change or audit-completion claim reviewed.

Blocking finding: scripts/audit_cruise.py:50 subscripts cfg.earth_model() before resolving its default None value. ccgins/pipeline.py:94–97 explicitly returns None for the unchanged example configuration. Therefore the required control execution aborts with TypeError before producing evidence. Resolve the default flat Earth before validation or accept None explicitly, and test the main entry path/default configuration.

Reporting correction: scripts/audit_cruise.py:4 claims changing cruise speed changes initialization scale. Both controls begin at rest, identity attitude, and zero position; ccgins/pipeline.py:132–145 uses fixed perturbation and covariance scales. Their initialization draw and scales are identical. The changed acceleration duration, vibration and subsequent learning can alter entry state, but the initialization-scale assertion is unsupported.

Helper correctness: flat inverse mechanization and ramp distance are consistent for the tested grid. Independent focused execution: 7 passed in 1.88s. This demonstrates the importance of testing the entry path in addition to the helper.

Re-review required after correction. No accuracy gain or end-to-end completion established.

## Re-review — PASS

Both findings are resolved in the revised candidate. flat_earth at scripts/audit_cruise.py:41–47 normalizes the default None model to explicit flat gravity, rejects incompatible explicit Earth models, and main resolves it once at :59 before using it for pure INS at :74. The default example-config test exercises the originally failing configuration resolution. The module description now correctly identifies vibration and pre-outage learning changes, without an initialization-scale claim.

Independent focused tests: 8 passed in 1.74s. No further blocking findings in this bounded diagnostic. Constant identity attitude is ENU/FLU consistent; force is the inverse flat mechanization and ramp distance has an independent analytical assertion. Paired seeds retain common bias/GNSS/noise draws; speed-dependent sample amplitudes and acceleration histories change by design. Exact zero lateral/vertical true velocity makes NHC perfectly modeled in this control; it must be disclosed when comparing against the maneuvering example. Three seeds cannot establish outage-tail guarantees. Evidence tables and full regression remain subject to separate review.
