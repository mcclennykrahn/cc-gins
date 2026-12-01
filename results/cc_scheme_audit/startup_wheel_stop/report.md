# Combined deployable chain: sensor startup + wheel_stop (fresh held-out 998001-040, run once)

Config: `configs/example_sim_wheel_stop.yaml`. It adds a simulated wheel with an online scale
factor, wheel-confirmed ZUPT, yaw-axis ZARU, and colored GNSS. Arms: the truth-perturbed warm
start vs the sensor-only startup with refusal. The sensor draws are identical in both arms,
and scoring starts at t >= 30 s. No code changed in this stage; the design was frozen at
7c52cf3 before the fresh run.

**Fresh held-out 998001-040: startup status**
* 39 of 40 seeds accepted. 998026 was refused: the vehicle stayed below 3 m/s until the 60 s
  deadline.
* 37 seeds were accepted at 10 s and are scorable.
* Two were accepted late: 998001 at 42 s and 998028 at 46 s.

**Accuracy on the 37 scorable seeds** (horizontal RMSE m, warm -> sensor)

| | warm | sensor |
|---|---|---|
| available pooled (median) | 0.880 (0.755) | 0.903 (0.799) |
| gap 60-90 pooled (median) | 1.279 (0.767) | 1.326 (0.840) |
| gap 120-180 pooled (median) | 1.349 (0.878) | 1.373 (0.835) |
| overall pooled (median) | 1.168 (0.904) | 1.196 (0.934); improved 12/37 |
| NEES/3, cov95 | 1.095, 0.924 | 1.129, 0.931 |

Dev (16 seeds, sanity check; 14 scorable): overall pooled 1.191 -> 1.230.

Seed 900 with the full chain, warm -> sensor:

| seed 900 | warm | sensor |
|---|---|---|
| available | 0.622 | 0.600 |
| gap 60-90 | 1.330 | 0.996 |
| gap 120-180 | 0.891 | 0.507 |
| overall | 0.909 | 0.667 |

**Reading**
* The deployable startup costs about 0.03 m of pooled overall RMSE with this sensor set. It
  cost about 0.28 m with IMU+GNSS+NHC alone (sensor_startup stage). With wheel aiding, stop
  updates and colored GNSS, the startup error is largely washed out.
* Covariance stays near nominal (cov95 0.93).
* For comparison: on the base reference (sensor_startup stage, 995 set, white config) the
  sensor-started system scored 4.445 m overall. This set is different (998), so the two
  numbers are not paired.
* This is simulation only, with a simulated wheel. DETECTION is FAIL; no V0.8 claim.
