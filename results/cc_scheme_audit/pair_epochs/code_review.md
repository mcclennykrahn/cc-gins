# Independent code review — PASS

Candidate: scheme_pair_epochs_1796027382360361064.
Reviewed current diff in scripts/audit_causal_navigation.py, scripts/audit_startup_service.py and tests/test_startup_service.py independently of the author. No production estimator/configuration diff.

No blocking findings. The previous summary's count check (parent scripts/audit_startup_service.py:28–30) could accept equal-count, differently timed comparisons from supplied evidence. This is an evidence-contract gap; the existing caller uses a common grid and it does not establish historical metric errors.

The producer now uses the same segment_masks function and scoring arguments as budget, retaining actual epochs for the three screens (scripts/audit_causal_navigation.py:75–78). summarize validates one-dimensional finite, strictly increasing timestamps and agreement with segment counts (:26–29), then requires exact baseline/causal timestamp equality (:33–36) before calculating paired differences (:44–45). Refused startups still stay in service denominators without requiring nonexistent causal epochs. Missing legacy epoch evidence fails closed, so old navigation.json files need regeneration rather than silent migration. Exact equality is appropriate for this producer's shared truth grid.

Regression independently executed: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m pytest -q tests/test_startup_service.py tests/test_causal_navigation.py — 14 passed in 1.47s. New tests cover shifted epochs, changed interior epochs with identical endpoints/counts, NaN, duplicates, and reversed ordering. Existing refusal/denominator tests remain passing.

Optional future coverage: a synthetic score()-to-summary integration test for half-open outage boundary epoch membership would further pin the producer contract; fresh end-to-end navigation evidence also exercises this path. This is not a blocking defect in the reviewed implementation. Whole-scheme scientific completeness and final evidence require separate assessment; this PASS is limited to the code changes.
