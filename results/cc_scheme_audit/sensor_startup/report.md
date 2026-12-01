# Sensor-only startup and refusal protocol

`Config.startup = "sensor"` replaces the truth-perturbed warm start
(`pipeline.initial_state`, which draws the initial error around truth) with
`ccgins.startup.sensor_startup`. It uses only IMU samples, GNSS fixes, the lever arm and
the sensor specs:

1. **Leveling.** Static prefix detected from the IMU (1 s blocks with white-noise spread and
   no mean drift, >= 2 s). Roll/pitch come from the mean specific force. The gyro-z static
   mean sets bg_z when no Earth rate is configured. x/y are not used because the stopped
   vehicle still rolls and pitches in the simulator, and that biased an earlier prototype by
   130-450 deg/h. Fallback when there is no static prefix: a 10 s moving window with a
   quadratic-GNSS acceleration bound below 0.3 m/s^2 and net rotation below 3 deg. Its tilt
   sigma includes a/g.
2. **Heading.** The GNSS course comes from a trailing 5 s regression, taken as the
   mid-window heading, corrected for the lever arm and carried to the current epoch with the
   leveled gyro chain. It is accepted only with >= 4 fixes, no gaps, speed >= 3 m/s, a fit
   residual <= 3 sigma and a window turn <= 45 deg.
3. **Velocity and position.** Velocity is the heading times the regression speed plus the
   forward specific force integrated since mid-window. Position is the fix minus R*lever.
   P0 comes from the same physics: GNSS noise including multipath, accel-bias tilt, a 1 deg
   slip allowance, and gyro-bias transport.
4. **Refusal** with a stated reason, and no navigation output, in any of these cases: no
   leveling interval, tilt > 20 deg, or no acceptable course within 60 s. Navigation starts
   at the accepted epoch.

The test `test_sensor_startup_never_reads_truth_state` checks that no truth is used: it sets
every truth state to NaN and requires a bit-identical result.

## Results (paired, identical sensor draws; scored t >= 30 s; horizontal RMSE m)

Dev (16 seeds; all 16 accepted, 14 at 10 s, 2 at 51/52 s; 14 scorable):

| | warm | sensor |
|---|---|---|
| seed 900 available / gap 60-90 / gap 120-180 / overall | 0.887 / 1.488 / 11.016 / 7.019 | 0.821 / 1.087 / 10.615 / 6.749 |
| pooled overall (median) | 4.045 (2.915) | 4.238 (2.329) |
| pooled gap 120-180 | 5.334 | 5.310 |
| NEES/3, cov95 | 1.623, 0.829 | 1.689, 0.800 |

Held-out 995001-995040, run once after the design was frozen:

* Status: 38 accepted, 2 refused (995008, 995037; vehicle below 3 m/s until the 60 s
  deadline).
* Acceptance time: 34 at 10 s. Four were accepted late, at 36, 43, 45 and 45 s, which is
  after the 30 s scoring start, so they are unavailable for scoring. 34 runs are scorable.

| scorable 34 | warm | sensor |
|---|---|---|
| available pooled (median) | 0.956 (0.874) | 0.937 (0.867) |
| gap 60-90 pooled (median) | 4.026 (2.610) | 4.952 (2.646) |
| gap 120-180 pooled (median) | 5.855 (3.038) | 6.023 (3.256) |
| overall pooled (median); improved | 4.161 (2.534) | 4.445 (2.569); 15/34 |
| NEES/3, cov95 | 1.707, 0.804 | 1.767, 0.774 |
| along/cross gap 60-90 | 3.821 / 1.266 | 4.849 / 1.003 |
| along/cross gap 120-180 | 5.585 / 1.758 | 5.802 / 1.617 |

The median initial yaw sigma is 4.2 deg.

## Reading

* The sensor-only start is deployable. It is slightly worse than the warm start on pooled
  held-out accuracy (overall 4.16 -> 4.45 m) and is mainly hurt along-track in the first
  outage. The warm start used privileged truth-centred information, so the warm numbers
  are an optimistic reference, not a deployable baseline.
* Initialization is available for 38/40 held-out seeds (34/40 by 30 s), compared with 4/8
  for the earlier causal startup_service.
* Consistency is about the same (NEES/3 1.71 -> 1.77) and remains overconfident in both
  arms. That is the open calibration item.
* The default stays `warm` for comparability with past evidence. `sensor` is opt-in and is
  the mode for any deployability claim.
* No parameter was tuned after the held-out run. The three code changes made after the
  held-out run (see protocol.json) either touch paths none of the 56 runs exercised or only
  re-associate the same rotation products. The regenerated JSON matches the frozen run to 4e-12 m.

Artifacts: `dev.json`, `heldout.json`, `*_summary.txt` (produced by
`scripts/summarize_startup_pairs.py <json> warm sensor -v`) and `protocol.json`.
