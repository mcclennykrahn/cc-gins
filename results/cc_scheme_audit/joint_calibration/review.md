# Review: joint_calibration (self-review + re-review, Grok Bot direct development)

No independent AI reviewer.

## Self-review
- **Error definition.** Errors use the existing exact inverse of the InEKF injection
  (`audit_joint_consistency.invariant_error`), so position residuals are not mixed with
  invariant coordinates.
- **Auxiliary states.** The aux states are marginalised by taking the core block of the
  covariance, which is valid for a Gaussian marginal.
- **Bias source.** `bias_est[:6]` is used, so the wheel scale state is excluded.
- **`at_speed` correctness.** It equals `from_spec` at 12 m/s and matches the simulator's
  per-sample sigma; both are tested.
- **Default behaviour.** The flag defaults to off, and a test confirms the default output
  is unchanged.
## Re-review
- **Pre-registration.** The decision rule was written to protocol.json before the fresh
  run, and the frozen diff hash was recorded.
- **Applying the rule.** It was applied as written even though accuracy improved. The
  candidate is kept opt-in and not promoted.
- **Conflicting evidence.** The seed-900 regression and the 16-seed dev regression are
  reported next to the fresh improvement.
## Outcome
PASS. Full suite: pytest.txt.
