# Independent code review — PASS

Candidate: scheme_scoring_metadata_1796042427958068345. Bounded review of the uncommitted scripts/audit_scheme.py and tests/test_scheme_audit.py diff against HEAD 6241595. No production estimator change and no whole-scheme completion claim.

No blocking findings. The parent implementation accepted invalid outage metadata and an invalid or prematurely ending scenario boundary (parent scripts/audit_scheme.py:15–22,93–98). This could silently relabel invalid negative-duration outages as availability or put logged observations after a claimed terminal endpoint. These are evidence-contract bugs; this review does not establish that any historical valid-config metric was incorrect.

The new common validation rejects nonfinite/nonnegative/ordering violations, invalid scoring starts and scenario ends preceding the logged history (scripts/audit_scheme.py:15–26), while preserving the existing two-ULP timing tolerance. segment_masks validates every outage with the established outage_end contract before constructing masks (:29–42). Materializing outages also avoids exhausting generator inputs before scoring. time_bins now applies the same scenario contract (:110–125). Sparse GNSS references remain valid when their final observation precedes the scenario end; legitimate outages may extend beyond the scenario (:96–107). No clipping or interpolation introduces fictitious observations.

Tests independently executed: OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 /tmp/ccgins-accuracy-venv/bin/python -m pytest -q tests/test_scheme_audit.py — 73 passed in 5.19s. Added cases cover invalid duration/start/nonfinite boundaries (:449–459), nonfinite/early scenario ends (:462–470), and sparse reference histories with a scenario beyond the last observation plus an extending outage (:473–482). Existing segment, fractional-boundary, endpoint and GNSS-reference tests pass.

Nonblocking coverage suggestion: directly parameterize segment_masks with empty/negative/duplicate epochs to pin its new standalone validation separately from budget validation. The reviewed implementation already rejects these inputs; this is additional coverage, not a correctness failure.
