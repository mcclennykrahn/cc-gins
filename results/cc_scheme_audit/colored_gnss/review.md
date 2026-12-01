# Review — colored_gnss + along_track_budget

Reviewer: Grok Bot, direct development (local review engines out of quota; this is a
self-review performed as a separate pass over the diff and evidence, not a second agent).

## Pass 1 — FAIL
- Full suite: 2 failures in `tests/test_multipath_state_audit.py`. The base class first used
  attribute names `mp/mp_sigma/mp_tau`, colliding with the existing `MultipathInEKF` script
  subclass, and padded Jacobians by `P.shape`, which double-padded the subclass (21 columns);
  the base also passed truncated `dx[:15]` to `_inject/_reset_jacobian`, breaking the
  subclass overrides that expect the full increment.
## Fixes
- Renamed base state to `cg/cg_sigma/cg_tau`; `_pad` pads only when the base augmentation is
  active and H is 15 wide; `update` passes the full `dx` to `_reset_jacobian/_inject` (core
  implementations only read 0:15) and embeds the 15×15 reset in an identity for the GM block;
  `enable_colored_gnss` refuses non-15-state filters.
## Pass 2 — PASS
- Full suite: 675 passed, 2 skipped (see delivery). `git diff --check` clean.
- Re-ran dev and held-out experiments after the fixes: per-seed JSON identical to the pass-1
  outputs (the rename/refactor did not alter the numbers).
- Flag off: suite incl. historical regression tests pass; seed-900 white numbers equal the
  427bb1f baseline (0.887/1.488/11.016/7.019 m).
- Math: GM discretization exact; cross-covariance propagated through first-order Phi on the
  core block (same approximation as the existing filter); Joseph form keeps symmetry
  (test); H for the GM block is identity in the antenna measurement only.
- Honesty: report states accuracy-neutral held-out result, seed-900 slight regression,
  default unchanged, consistency figures descriptive; no V0.8/DETECTION claim. Held-out
  seeds were run once after freezing; dev seeds were not used to tune anything (no knob).
- Along-track diagnostic: unmodified replay is bit-exact vs production (all 32 outages);
  counterfactuals are labelled oracle; the scoring-window difference (entry epoch excluded)
  is disclosed.
- Final full suite after docstring tidy: 675 passed, 2 skipped.
