# Independent final evidence review — PASS

Candidate scheme_pair_epochs_1796027382360361064. Reviewed docs/scheme_pair_epochs_audit.md and external before/after budgets, signed traces, navigation/navigation.json, summary.json, validation.json and pytest.txt. No blocking findings.

Independent recomputation verified:

- Before and after budget JSON objects exactly equal. All three before/after signed error CSV byte sequences exactly equal, with SHA256 matching validation.json for seeds900/170001/170002.
- Every displayed budget table cell matches its source rounded to displayed precision. GNSS-only and pure-INS figures match the fresh budget, including mean outage speeds and the constant-bias/prior scales.
- All27 warm/sensor service table rows match navigation.json rounded to displayed precision. Every available baseline/causal screened segment pair has exactly equal actual epochs and valid counts. Nine diagnostic starts times three segments gives27 checked pairs. All nine starts are10s.
- Anchor and held-out summaries exactly reproduce summarize(). Fresh held-outs have8/8 available and7/8 all-screen passes; seed170006 fails the short-gap5m screen. Anchor is kept separate.
- Loading the parent's scripts/audit_startup_service.py and applying it to the fresh rows gives exactly equal numeric summaries, supporting the report's no-summary-value-change claim.
- Full regression artifact records567 passed in83.35s. Independent focused code-review regression was14 passed in1.47s. This review checked the full-regression artifact rather than repeating the full suite.

Source citations checked against current code for simulator synthesis, GNSS lever prediction, invariant model/covariance, initialization, constraints, outage handling/logging, and new scored epochs. Parent count-only check is at parent scripts/audit_startup_service.py:29–31 (report citation corrected to29–31 before commit). New producer epochs use the same masks as budget at scripts/audit_causal_navigation.py:75–80; comparison enforcement is scripts/audit_startup_service.py:25–36.

The report correctly limits the fix to the evidence contract and explicitly states that the historical caller's common grid does not establish prior metric falsity. It separates warm/sensor initialization comparison from production before/after, unaided priors from aided targets, descriptive screens from acceptance bounds, and simulator evidence from operational/field validation. DETECTION remains FAIL, confirmed_v08=false, and MID_AUDIT is justified. No claim of overall completeness or V0.8 acceptance.

Nonblocking editorial note: the sentence saying fresh regression/service evidence will follow 'once complete' can be shortened now that the later final section is complete. No scientific conclusion depends on that sentence.
