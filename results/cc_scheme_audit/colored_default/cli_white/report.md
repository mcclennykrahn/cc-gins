# cc-gins simulation report

- Config: `configs/example_sim_white.yaml`
- Scenario: seed=900, duration=180s, dt=0.01s, IMU samples=18001, GNSS epochs=180
- Outages: 60s+30s, 120s+60s
- Filter: `inekf`, pseudo=`nhc`, monitor=`none`, ACI=off
- Metrics window: t >= 30s

## Metrics

| Metric | Value |
| --- | --- |
| Horizontal RMSE [m] | 7.019 |
| 3D RMSE [m] | 7.060 |
| Maximum horizontal error [m] | 27.684 |
| Maximum 3D error [m] | 27.692 |
| ANEES (position, 3D) | 2.189 |
| Mean 2D NEES | 4.100 |
| Mean 3D NEES | 6.568 |
| 2D NEES 95th percentile | 9.316 |
| 95% NEES coverage (2D) | 0.829 |
| Runtime per IMU step [us] | 58.2 |
| Total run wall time [s] | 1.052 |

## Outages

| Start [s] | Duration [s] | Max horizontal error [m] | End error [m] | ANEES | 95% coverage |
| --- | --- | --- | --- | --- | --- |
| 60.0 | 30.0 | 2.519 | 1.713 | 1.118 | 1.000 |
| 120.0 | 60.0 | 27.684 | 27.684 | 2.108 | 1.000 |

NEES consistency: ANEES is the mean 3D position NEES divided by 3 (target 1.0); the 95% coverage uses the 2D threshold chi2_2(0.95) = 5.991.
