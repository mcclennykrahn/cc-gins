# When a sensor-only heading candidate first becomes available

## Online error budget

The current example gives **7.019 m overall horizontal RMSE** on seed 900. The final outage contributes 98.46% of horizontal squared error and reaches 27.684 m at 179.9 s. The previously reported 7.173 m describes an earlier baseline. The 180 s GNSS update is scored separately from the preceding outage. The table gives horizontal / vertical RMSE in metres. A before-and-after replay of the same inputs produced byte-identical budget JSON and signed error histories for all three seeds.

| Seed | Available 30–60 s | Available 90–120 s | Terminal 180 s | All available | Outage 60–90 s | Outage 120–180 s | Overall |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 900 | 0.989 / 1.186 | 0.768 / 0.474 | 1.387 / 0.378 | 0.887 / 0.902 | 1.488 / 0.677 | 11.016 / 0.640 | 7.019 / 0.763 |
| 125001 | 1.217 / 0.503 | 1.117 / 0.762 | 1.954 / 0.134 | 1.169 / 0.645 | 1.912 / 0.266 | 12.249 / 1.053 | 7.826 / 0.790 |
| 125002 | 0.889 / 1.069 | 0.685 / 0.905 | 0.935 / 1.564 | 0.794 / 0.992 | 2.723 / 0.600 | 11.040 / 1.373 | 7.103 / 1.104 |

On seed 900 the successive 10 s horizontal RMSE bins within the first outage are 0.27, 1.58 and 2.02 m. In the final outage they grow from 0.86 to 2.15, 3.96, 7.09, 12.99 and 22.09 m.

The 180 s run scores matched IMU-origin estimates from 30 s. Raw antenna GNSS gives 1.427 / 2.125 m on seed 900, consistent with the 1.58 / 2.06 m stationary horizontal / vertical scales for independent white errors of 1 / 2 m per axis and 0.5 m correlated multipath per axis. The simulation adds the rotated body lever arm at the fix epoch (`ccgins/sim.py:229–243`).

The IMU synthesis converts 30 deg/h and 5 mg to 0.0001454 rad/s and 0.04905 m/s² (`ccgins/sim.py:203–210`). The ARW and VRW densities are 0.00008727 rad/√s and 0.001667 m/s/√s. From exact alignment, a constant one-sigma accelerometer bias alone gives 22.1 and 88.3 m per-axis endpoint error after 30 and 60 s. Gyro bias coupling through gravity gives 6.42 and 51.4 m. Seed 900 pure INS reaches 21.39 and 101.89 m horizontal error. Actual mean forward speeds in its gaps are 10.13 and 8.95 m/s despite the 20 m/s configured maximum. This is a demanding but interpretable synthetic outage test.

For planning, the earlier 32-run warm-start study gives horizontal RMSE medians of 0.97, 2.55 and 3.37 m for available, short and long outage segments. Corresponding empirical 90th percentiles are 1.35, 8.38 and 7.18 m. The long outage dominated 21 of 32 runs. These targets depend on the prior, motion and sensor model. The end-to-end review covers frame conventions, integrator ordering, gravity and Earth rotation, GNSS timing, process covariance, Jacobians, bias observability, NHC/ZUPT and outage handling. [Equations, source lines and ensemble evidence](scheme_independent_outage_tails_audit.md)

## Heading availability at startup

The online benchmark initializes attitude, velocity and position from perturbed truth (`ccgins/pipeline.py:132–145`). To quantify when the sensors might supply heading, we evaluated the existing trailing five-second GNSS antenna-course fit at every valid fix. It requires at least four fixes, fitted horizontal speed of at least 3 m/s and at most 3 degrees of integrated measured rotation. The first passing epoch is selected using sensor data. Body yaw truth enters only when scoring that epoch. Course assumes forward travel and can differ from yaw during slip or rotation.

Seed 900 first qualified at 10 s with +4.24° yaw error. Of 16 held-out drives (125001–125016), 14 first qualified at 10 s. The others first qualified at 44 s and 108 s. A system that requires this candidate would miss the 30 s scoring start twice and an entire first outage once. Median absolute yaw error at the first candidate was 3.36° across the 16 held-out drives, with a maximum of 6.22°. No heading was injected into the online filter. No new production defect or online accuracy gain was established.

Reproduce from the repository root with `python -m scripts.audit_first_course --out course.json --seeds 900 $(seq 125001 125016)`. Use `python -m scripts.audit_scheme --out before --seeds 900 125001 125002` for the online budget, 10 s bins and signed epoch histories.

## Remaining work

A causal cold-start benchmark needs an explicit unavailable state before alignment, position and velocity at the initialization epoch, joint uncertainty for tilt, course and lever-arm compensation, and independent validation on low-motion and reverse-motion starts. Report time without a solution alongside post-alignment accuracy to avoid censoring difficult runs. Pre-gap covariance calibration remains open. This checkpoint contains online warm-start and offline diagnostic results only. DETECTION remains FAIL and confirmed_v08 is false.
