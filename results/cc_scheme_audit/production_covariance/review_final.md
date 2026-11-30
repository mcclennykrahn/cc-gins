# Independent final review — PASS (bounded change)

Candidate scheme_production_covariance_1796049040462678829, reviewed against parent e017cee5339166fbfa32bb4fdfd3c3f2a592401a. This PASS concerns the production-scoring fix and associated evidence, not completion of the whole positioning audit or DETECTION.

The initial FAIL and evidence re-review FAIL remain preserved in adjacent code.md and rereview.md reports. Both findings are resolved:

- metrics.py:53–61 now rejects material asymmetry, averages tolerated floating-point asymmetry, and Cholesky-validates the same symmetric covariance used by inverse-based consistency scoring at:72–74. The concrete near-singular bypass from initial review is rejected. History shape/finiteness/epoch checks at:40–47 are correctly short-circuited for scalar timestamps and reject invalid pre-start histories intentionally.
- results/cc_scheme_audit/production_covariance/verify.py now compares navigation outputs exactly, consistency outputs with declared rtol1e-10/atol1e-12, and records actual differences. The stale exact-production-equality claim was removed. I independently reran final verifier via `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m results.cc_scheme_audit.production_covariance.verify --evidence /workspace/ccgins-v08/results/cc_scheme_audit/production_covariance_1796049040462678829`; exit0. Largest recorded consistency delta is4.440892098500626e-16; coverage deltas are0.

Independent validation:

- Final-code focused suite tests/test_scheme_audit.py:98 passed in2.02s.
- Recomputed all7 segment dictionaries from signed CSV traces on900/178001/178002 independently: counts,H/V RMSE,H maxima/endpoints,SSE fractions match at1e-12 tolerance. See independent_trace_check.json.
- All21 H/V/SSE segment table rows in docs/scheme_production_covariance_audit.md match budget.json to displayed rounding.
- Before/after complete budget bytes and signed traces are identical; independent SHA256 values match verifier output.
- Documentation distinguishes exact unchanged navigation from covariance roundoff, preserves warm-start/synthetic/field-tail limitations and historical baseline distinction, and retains DETECTION FAIL/confirmed_v08=false. No estimator improvement or overall audit-completion claim is made.

Minor documentation precision: current covariance rejection extends through metrics.py:61, whereas prose cites40–58; the operative averaging citation55–58 includes actual averaging line57. This does not affect correctness or reproducibility. Extreme finite-value overflow and invalid outage specifications remain explicitly outside scope. Full final regression result is owned by the parent runner and was not independently rerun in this review.
