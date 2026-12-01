# Review: wheel_stop (self-review + re-review, Grok Bot direct development)

There was no independent AI reviewer; both passes are the author's.

## Self-review
- **Physical justification.**
  - Zero velocity and zero yaw-rate at a confirmed stop hold for any ground vehicle.
  - Roll and pitch are deliberately excluded.
  - The stop needs both the IMU quiet detector and the wheel-zero test.
  - A test checks that every stop update fell at a true stop (|u| < 0.5 m/s).
- **Statistics.**
  - The windowed test uses the standard error of the mean.
  - ZARU R is the white-noise variance of a 10-sample mean.
  - Windows do not overlap, so updates are independent.
  - NEES and cov95 stay essentially unchanged on all three sets; no overconfidence was
    introduced.
- **Validation.**
  - `zaru` without `zupt` raises an error.
  - A negative or non-finite window raises an error.
  - The default guard behaviour is unchanged when window_s = 0, and the existing tests pass.
- **Bug found and fixed:** a missing `deque` import, caught by the first experiment run
  before any numbers were recorded.
## Re-review
- **Honesty.**
  - The dev 30 s gap gets worse (1.088 -> 1.143), and so does seed 900's 30 s gap. Both are
    reported.
  - 993038 is not fixed and its cause is explained.
  - 993001-040 is labelled as re-used, and the fresh 997001-040 set is the clean check.
- **Scope.** This is a new config file; the base wheel config is untouched, so its earlier
  evidence still reproduces.
- **Known limits.**
  - ZARU's R ignores bias random walk within 0.1 s, which is negligible.
  - The wheel-zero test assumes encoder noise is white with the reported sigma.
  - A real encoder at rest reads exactly 0, which would make confirmation easier, not harder.
## Outcome
PASS on re-review. The full suite results are in pytest.txt.
