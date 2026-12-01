# cc-gins simulation report

- Config: `configs/example_sim.yaml`
- Scenario: seed=900, duration=180s, dt=0.01s, IMU samples=18001, GNSS epochs=180
- Outages: 60s+30s, 120s+60s
- Filter: `inekf`, pseudo=`nhc`, monitor=`none`, ACI=off
- Metrics window: t >= 30s

## Metrics

| Metric | Value |
| --- | --- |
| Horizontal RMSE [m] | 7.049 |
| 3D RMSE [m] | 7.082 |
| Maximum horizontal error [m] | 27.844 |
| Maximum 3D error [m] | 27.850 |
| ANEES (position, 3D) | 1.008 |
| Mean 2D NEES | 2.034 |
| Mean 3D NEES | 3.023 |
| 2D NEES 95th percentile | 3.424 |
| 95% NEES coverage (2D) | 1.000 |
| Runtime per IMU step [us] | 70.3 |
| Total run wall time [s] | 1.269 |

## Outages

| Start [s] | Duration [s] | Max horizontal error [m] | End error [m] | ANEES | 95% coverage |
| --- | --- | --- | --- | --- | --- |
| 60.0 | 30.0 | 2.595 | 1.848 | 0.486 | 1.000 |
| 120.0 | 60.0 | 27.844 | 27.844 | 1.154 | 1.000 |

NEES consistency: ANEES is the mean 3D position NEES divided by 3 (target 1.0); the 95% coverage uses the 2D threshold chi2_2(0.95) = 5.991.
