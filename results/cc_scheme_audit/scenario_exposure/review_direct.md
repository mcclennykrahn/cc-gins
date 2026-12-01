# Closure review — scenario_exposure + matched_antenna (direct development round)

Reviewer: Grok Bot (direct development on the 云电脑; local AI engines had no quota).
Scope: inherited uncommitted diff (`scripts/audit_exposure.py`, `tests/test_audit_exposure.py`,
one-line integration in `scripts/audit_scheme.py`, `results/cc_scheme_audit/scenario_exposure/`),
plus the interrupted antenna audit, closed as `results/cc_scheme_audit/matched_antenna/`.

Prior independent review of exposure (inherited, `reviews/exposure_1796060706074512150.md`):
initial FAIL (0*inf NaN from inactive squared speeds) → fixed → re-review PASS, with an open
item: the stored after-budget was produced before the fix (≤4.5e-13 m distance drift) so
`verify.py` failed its exact-equality check.

Checks performed in this round:
1. Read the code diff. Exposure only reads truth chords for post-processing and is attached to
   the audit JSON; it is not referenced by `ccgins/` (production) — confirmed by grep.
2. Re-ran `verify.py` against the stored evidence: FAIL (`stale exposure diagnostic`), exactly the
   open item. Diff of fresh vs stored after-budget: only `overall` exposure fields, max
   4.55e-13 m / 3.6e-15 m/s. Regenerated before (clean 427bb1f worktree) and after (this tree)
   budgets; `verify.py` now PASS: legacy budget exact-equal after removing `scenario_exposure`,
   signed error CSVs byte-identical on 900/180001/180002, independent chord integral matches.
   Stored before/after/validation JSON in the stage folder replaced with the regenerated ones.
3. Antenna audit reproduced byte-identically; report numbers transcribed from budget.json.
4. Full suite: see delivery (run after these edits).

Outcome: PASS. Nothing here changes the navigation trace; no accuracy claim. The exposure
numbers (seed 900 long gap 537.1 m at 8.95 m/s mean) are context for the along-track work.
DETECTION=FAIL, confirmed_v08=false.
- Full suite: 662 passed, 2 skipped (74.4 s), git diff --check clean.
