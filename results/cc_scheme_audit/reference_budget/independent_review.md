# Independent code review — scheme_budget_1796024587882101354

Verdict: PASS for the bounded diagnostic extension. Whole-scheme acceptance is not established; DETECTION remains FAIL and confirmed_v08=false.

Reviewed `scripts/audit_scheme.py` and `tests/test_gnss_reference_budget.py` independently. No blocking issue found.

- The new GNSS reference helper selects valid observations at or after the scoring start, subtracts the true antenna position `p + R lever`, and preserves the full scenario end and actual outage boundaries. It does not interpolate missing fixes or fabricate GNSS-only outage estimates. Aggregate `gnss_only` retains its previous overall computation while additional rows expose available intervals and the terminal fix.
- Sparse observations ending before the scenario end no longer implicitly define a false terminal epoch for these added segment rows. This is a new reporting capability, not an estimator accuracy fix.
- Pure INS vertical RMSE uses the same propagated epochs as horizontal RMSE and does not change mechanization or online filtering.
- Tests independently exercise a rotated nonzero lever arm, invalid poisoned observations, exclusion before scoring, absence/presence of terminal fixes, unchanged scenario intervals when the final fix is missing, no scored fixes, and an analytic vertical constant-acceleration solution.

Independent validation: `/tmp/ccgins-accuracy-venv/bin/python -m pytest tests/test_gnss_reference_budget.py tests/test_scheme_audit.py -q` — 54 passed in 1.83s.

GNSS reference rows sample sparse valid antenna epochs; online rows sample posterior IMU-origin navigation epochs. Reports must disclose those distinct sampling schemes. Before/after legacy equality and complete regression remain the primary agent's responsibility. Evidence/report review pending.

## Independent evidence/report review

Verdict: PASS for the bounded MID_AUDIT delivery. Independently parsed both fresh budget files and verified every one of the 36 online/GNSS/pure-INS table rows against after/budget.json at the stated rounding precision. All legacy fields match exactly after removing only the newly added GNSS segment map and pure-INS rmse_v; signed trajectory CSV bytes match on 900/166001/166002, and recorded SHA256 hashes match actual files. Compact versioned before/after summaries and paired verification match external stage evidence. GNSS disjoint available rows plus the terminal row conserve the aggregate fix count.

Checked parent/current reporting source references and the cited implementation locations for NHC timing/sigma, truth-relative initialization, propagation/update/logging order, IMU units and frame conventions, invariant injection/Jacobians, and GNSS antenna sign. The report accurately separates the new missing diagnostics from demonstrated estimator defects and discloses differing GNSS/online sampling, shared initialization, analytic unaided assumptions, lack of operational tail evidence, and absent smoothing. Seed900 long-gap SSE fraction 98.4624% and current overall H RMSE 7.019110m are supported; historical 7.173m is not fabricated as a fresh measurement. Recorded regression log ends with 535 passed in 135.55s. Targets are explicitly provisional and do not lower acceptance gates. No blocking evidence or scope issue found. Whole audit remains incomplete; DETECTION FAIL and confirmed_v08=false must remain unchanged.
