# Independent review — outage identity

Initial verdict: FAIL (2026-11-30 UTC). Reviewed production metrics, audit segment masks, and focused regressions. No repository edits made by reviewer.

## Finding requiring correction

`scripts/audit_scheme.py:36` still constructs disjoint GNSS-available segment keys using lossy `:g` float formatting, so multiple available intervals overwrite one another. The same identity defect fixed for outage masks therefore remains in the other segment rows.

Independent reproducer: outages `[(1.0000001, 1e-8), (1.0000003, 1e-8)]`; logged times `[1,1.00000005,1.0000001,1.00000011,1.0000002,1.0000003,1.00000031,1.0000004]`; `t_start=1`, `scenario_end=1.0000004`. The aggregate `available` mask contains six samples, but the only retained `available_1_1` row contains one; together with terminal availability, the disjoint rows account for only two samples. Fix by disambiguating nonempty available rows as well; add conservation of available partition epochs.

The outage-name correction itself correctly retains nested same-start fractional windows, close-start windows, and exact duplicate supplied outages. Default 30/60 second outage labels are unchanged by inspection. Full/focused regression and re-review pending.

## Re-review

Final verdict: PASS. The author corrected available-row identity in `scripts/audit_scheme.py:33-40`, collecting nonempty interval rows and disambiguating their labels before constructing the dictionary. The new partition regression covers that failure mode.

Independent validation:

- Focused regression: `OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/cc-audit-135/bin/python -m pytest tests/test_scheme_audit.py tests/test_cli.py -q` → **68 passed in 5.97s**.
- Independently reran the original close-boundary reproduction above. Disjoint available rows plus the terminal row now exactly partition all six available epochs, and both outage windows remain present.
- Loaded original `HEAD:ccgins/metrics.py` in a separate namespace and compared its entire `summarize` dictionary against the new implementation on a deterministic random 180 s synthetic error log using default outages `(60,30)` and `(120,60)` and `t_start=30`: exact equality.
- Inspected generated label alphabets: legacy numeric outage/available labels cannot already contain `_window_`, so the index suffix cannot introduce a second collision in these call sites. Duplicate identical supplied outages retain separate entries. No estimator, gate, covariance, scoring point or time-window comparison changed.

No unresolved review findings in the final three-file implementation diff. This review validates the bounded reporting fix; it does not certify whole-scheme operational startup, outage-tail claims, DETECTION, or V0.8 acceptance. Full regression and final evidence report remain the author's responsibility.

## Independent evidence review

Verdict: PASS for the bounded report and available evidence; final full regression is explicitly pending at this review timestamp.

Read the complete candidate report against source and fresh `before/budget.json`. Independently checked all **84** numeric segment-table entries at their printed precision, GNSS-only H/V, and all six pure-INS H RMSE/endpoint pairs. Seed900 current overall7.019110m is correctly separated from historical7.173m; long-gap98.4624% SSE is supported, and heldout165001's nearly equal outage contributions correctly limits generalization. No fabricated before/after estimator improvement is claimed.

Recomputed one-axis30/60s turn-on-bias and base ARW/VRW scales from code-resolved units. Found and requested correction of a small60s gyro-bias rounding typo; report now correctly prints51.3650m. GNSS stationary H/V expectations agree with the configured per-axis white and multipath variances. Current source references for unit conversions, frames, mechanization order, GNSS payload/timing, InEKF Jacobians/injection/reset, initial covariance, NHC cadence, and posterior logging were inspected and support the text. Pre-change bug citations were checked against `git show HEAD`.

Independently compared the entire parsed before/after budget JSON and the raw signed CSV trace bytes: exact equality for900/165001/165002, with SHA256 values matching paired_verification.json. No filter equation, aiding, timing mask, or DETECTION gate changed. Provisional target ranges are labeled non-guarantees; truth-aided warm start, operational startup covariance, field/tail validation and absent RTS remain explicit limitations. MID_AUDIT / confirmed_v08=false / DETECTION FAIL remain honest. This verdict does not replace the pending final full-regression result or certify whole-scheme completion.

Final validation addendum: inspected `regression.json`, pytest.log terminal summary and finalized report validation paragraph. Full regression **531 passed in101.03s (0:01:41)** with exit0; no remaining pending validation claim in the final report. Final code and evidence verdicts remain **PASS**. Whole-scheme MID_AUDIT and DETECTION limitations remain unchanged.
