# Self-review + re-review: divergence_refusal

## Self-review
- **Protocol order:** the exploration used train halves only (`train_explore.json`, kept in the notes).
  The protocol and rule were written before the train+test run. The test half was scored once by the
  committed evaluator.
- **Selection:** uses train rows only (`select_k`). Test numbers are reported for the selected k and
  for k=1.
- **Latching and MI counting:** unit-tested. So are the k selection, the windowed NIS, and that
  `pseudo_trace` exists only with `log_covariance` and does not change the solution.
- **pipeline change:** a diagnostic append only (no state change). Off-by-default output is
  bit-identical (tested).
- **Full suite:** see pytest.txt.

## Re-review findings and resolutions
1. **The headline PASS hides low availability.** Added a cost section with false refusals per
   duration. ICM20602 refuses all 60 s outages.
2. **1 Hz scoring:** MI epochs are counted at 1 Hz, so a sub-second crossing could be missed. The
   error is smooth at those speeds; disclosed.
3. **"Bad" definition:** an outage is "bad" if any epoch is ≥ AL, not only the end. That is why i300
   has 1 bad outage although its max end error is 13.8 m.

Outcome: PASS as a conservative refusal rule (self-review and re-review). No independent reviewer.
It is not a discriminating detector.
