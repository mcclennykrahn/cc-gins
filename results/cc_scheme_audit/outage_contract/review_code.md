# Independent code review — outage contract

Verdict: PASS for the bounded production scoring fix. Reviewer: independent_review child agent. No code edits made by reviewer. This is not whole-scheme completion or accuracy acceptance.

Reviewed the current diff against parent d616ec38e515b1fd43c99acf852c1ca2f21472b9, ccgins/timing.py, simulator/audit consumers, tests and reproduction.json.

Confirmed parent bug: ccgins/metrics.py parent lines 62–83 materializes outages but does not validate them before labeling and window scoring. Negative starts are accepted, zero/negative-duration windows silently produce null outage errors, and infinite duration fails incidentally during integer label conversion. The reproduction accurately distinguishes the first three accepted cases from the fourth rejected case. The fourth is an exception-contract improvement, not evidence that infinity previously produced a metric.

Current metrics.py:66 calls the shared outage_end validator before labels and metrics. The same validator is used by sim.py:222 and scripts/audit_scheme.py:34. It rejects negative/nonfinite start, nonfinite or nonpositive/reversed endpoints, overflowed endpoints and positive durations lost to floating-point rounding. metrics.py:82–83 uses the validated endpoint. Iterator materialization is preserved. The change does not forbid overlaps, fractional windows, windows beyond the observed horizon, or valid unobserved windows; these match simulator/audit semantics.

Regression review: added parameterized cases exercise invalid windows even when they lie outside selected epochs; the valid fractional/overlapping/extended case checks half-open endpoints, missing observations and union NEES without overlap double-counting. Independently ran tests/test_scheme_audit.py: 109 passed in 2.07s. Independently compared parent/current results on 100 deterministic randomized valid five-window sets with positive-definite correlated covariance and one-shot iterators: exact equality in all cases.

No blocking correctness or regression finding. Broader numerical overflow of otherwise finite scoring histories is outside this diff; no claim that the present fix addresses it. Evidence/whole-scheme report review remains separate.
