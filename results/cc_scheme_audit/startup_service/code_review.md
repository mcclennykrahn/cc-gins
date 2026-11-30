# Independent code review — startup service summary

Verdict: PASS (bounded audit instrumentation; no estimator promotion).

Reviewed scripts/audit_startup_service.py, scripts/audit_causal_navigation.py integration, and tests/test_startup_service.py independently of implementation. No blocking correctness issue found.

- Refused startup remains in attempted/service denominators and contributes no invented navigation error; conditional accuracy is explicitly separate (audit_startup_service.py:34–48).
- Paired RMSE changes use only usable scenarios, preserving the same baseline scenario and segment; all-refusal conditional metrics are null rather than NaN (lines39–48).
- Frozen2/5/15m H-RMSE screens are descriptive engineering objectives, explicitly not acceptance gates or reliability claims (lines1–10). Joint service count requires every screen and an available startup (lines49–50).
- Unknown statuses, duplicate draws, nonfinite/negative errors and mismatched segment counts fail explicitly. Tests exercise mixed refusal/failure, all refusal, pairing arithmetic and bad evidence.
- Existing caller starts causal replay before30s on the same fixed original10Hz grid, so matching counts correspond to matching scored epochs here. The summary itself has no timestamp arrays and does not independently prove epoch identity; retain this caller precondition if reused elsewhere.
- Existing assured stationary-prefix/forward-travel assumptions and uncalibrated diagonal startup prior remain experimental. This diff does not resolve them or change production navigation.

Independent targeted regression:9 passed in1.49s (tests/test_startup_service.py and tests/test_causal_navigation.py). Full regression and measured-run report require separate evidence review. Report held-out-only summaries separately from known seed900; a pooled descriptive result must not be labeled entirely held-out.
