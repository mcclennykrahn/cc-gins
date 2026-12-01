# Review: field_outage_tails (self-review + re-review, Grok Bot direct development)
No independent AI reviewer.

**Self-review**
- Calibration is held out: mount angles and NHC sigma are estimated on the other fold
  without truth.
- Outages are created by deleting real RTK epochs; everything else is real.
- The end NEES uses the 2D position covariance against the real reference.
- A unit test covers the binning and tail statistics.

**Re-review**
- Limits are stated explicitly: one drive, dependent outages, only speed matched, no real
  data above 11.5 m/s.
- KITTI is excluded, with the reason given.
- No gate is derived from this; the numbers are descriptive.

Outcome: PASS. The full suite is in pytest.txt.
