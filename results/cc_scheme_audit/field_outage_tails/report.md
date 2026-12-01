# Real-recording GNSS-outage tails vs simulator, binned by speed

Script: `scripts/field_outage_tails.py`. Full per-outage rows and per-bin tables are in
`tails.json`.

## Data and method

**The real data** is the only real recording in the repo with a real IMU, real GNSS and a
reference: i2Nav-WHU.
- One drive of 1617 s in Wuhan, open sky.
- Four real IMUs: ICM20602 (consumer), ADIS16460, ADIS16465 (industrial), and i300 (tactical
  MEMS).
- Real 1 Hz RTK, and a post-processed reference.

KITTI is not used. Its IMU and pose both come from the same OXTS unit and its GNSS would be
synthetic, so it is not an independent field test.

**Method**
- For each IMU and each time-fold test half, 30 s and 60 s outages are injected by deleting
  RTK epochs.
- Outages within one run are spaced by 60 s of RTK, with 4 staggered start offsets
  (50/80/110/140 s) as separate runs. That gives 432 real outages.
- The filter is the repo's real-data baseline: InEKF + NHC + mount angles + correlation-aware
  NHC sigma. The mount angles and NHC sigma are calibrated without truth on the other fold.
- The simulator side is the reference scenario (colored default) over 993001-040, with 80
  outages.

**Speed coverage**

| | outages | speed range | median speed |
|---|---|---|---|
| real | 432 | 0.4-11.5 m/s | 8.8 m/s |
| sim | 80 | 0-18.9 m/s | 10.9 m/s |

So speeds can be matched only from 0 to 15 m/s, and most of the real data is at 5-10 m/s.

## Horizontal error at outage end, 5-10 m/s bin (median / p90 / max, m; cov95 = 2D NEES <= chi2(0.95) at end)

| source | 30 s | 60 s | 60 s cov95 |
|---|---|---|---|
| i2Nav i300 (n=40/38) | 1.09 / 2.06 / 10.36 | 2.69 / 7.24 / 13.78 | 1.00 |
| i2Nav ADIS16465 | 1.16 / 1.93 / 4.37 | 2.61 / 5.66 / 14.99 | 0.92 |
| i2Nav ADIS16460 | 1.81 / 3.60 / 7.59 | 4.68 / 11.06 / 24.30 | 0.76 |
| i2Nav ICM20602 | 1.73 / 8.53 / 26.22 | 5.72 / 33.78 / 151.12 | 0.92 |
| sim spec (n=11/9) | 4.01 / 17.82 / 31.91 | 4.71 / 34.72 / 44.83 | 0.89 |

Other bins (sim n is small):
- 60 s at 10-15 m/s, sim (n=19): 7.58 / 21.20 / 66.07, cov95 0.84.
- 60 s at 10-15 m/s, i2Nav: n is only 4 per IMU. Medians are 2.6-5.8 m for the three better
  IMUs and 33.1 m for ICM20602.

## Reading

* **Matched in speed, the simulated IMU sits between consumer and industrial grade.** Its
  60 s median (4.7 m) matches ADIS16460 and ICM20602. Its 30 s and 60 s p90 tails (18 m and
  35 m) are much heavier than the industrial and tactical IMUs (2-11 m). They are similar
  only to the consumer ICM20602 at 60 s.
* **The simulated outages start from worse GNSS.** Sim GNSS is 1 m plus multipath, while
  real RTK is cm-level. Part of the sim tail comes from worse bias and heading at outage
  entry, not from worse IMUs.
* **Real-data overconfidence is concentrated on two IMUs:** ADIS16460 (cov95 0.76-0.78) and
  ICM20602 at 10-15 m/s (0.75-0.83). ADIS16465 and i300 are consistent or conservative. This
  is an IMU-noise-table mismatch for those sensors, not a filter-structure issue. It is an
  input for the uncertainty work.
* **Heavy tails are real.** The max end error is 24-151 m on the ADIS16460 and ICM20602 at
  60 s. A percentile gate (p90) is therefore more meaningful than a mean, and any tail target
  must be IMU-grade-specific.

## Limits (honest)
* One vehicle, one drive, one city, and open sky.
* Outages from staggered runs overlap in time and come from one trajectory. They are
  dependent, so these are descriptive tails, not certified percentiles.
* There is no real data above 11.5 m/s.
* Grade and GNSS entry quality are not matched, only speed.
* The real-data filter uses the repo's real-data config (RTK epoch sigma, wide bias prior,
  Earth rate on). It is not the simulator config.
* No V0.8 claim; DETECTION is FAIL.
