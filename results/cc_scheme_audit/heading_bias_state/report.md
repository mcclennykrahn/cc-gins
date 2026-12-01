# heading_bias_state: estimate the heading mounting bias as a state (separate simulated configuration)

Pre-registered in `protocol.json` and frozen in commit 75878f0 before any run of the bias-state config.
Config: `configs/example_sim_wheel_stop_heading_bias.yaml`. This is a simulated dual-antenna heading
(white noise 0.3 deg, constant bias drawn with sigma 0.1 deg), available only at valid GNSS epochs.
The filter state uses the simulator's own prior of 0.1 deg. No tuning was done.

## Fresh seeds 996201-996240 (never used before; 3 paired variants)
| variant | mean RMSE_h m | 30 s end m | 60 s end m | mean ANEES_pos | mean cov95_h | min cov95_h |
|---|---|---|---|---|---|---|
| wheel_stop | 1.000 | 1.370 | 1.458 | 0.908 | 0.964 | 0.338 |
| + heading (bias as white) | 0.875 | 1.124 | 1.187 | 1.153 | 0.906 | 0.210 |
| + heading, bias **state** | **0.802** | 1.022 | 1.142 | **0.920** | **0.956** | 0.190 |

Seeds where the bias-state variant beats wheel_stop: RMSE 29/40, 30 s end 29/40, 60 s end 27/40.

Pre-registered criteria, all **PASS**:
- cov95 is 0.956 against a floor of 0.93.
- ANEES is 0.920 against a ceiling of 1.15.
- RMSE is 0.802 m against 1.000 m for wheel_stop.

The minimum per-seed coverage (0.190) comes from seed 996220. That seed is already bad without heading:
wheel_stop gives cov95 0.338 and ANEES 3.01 on it, so heading did not cause it. Without 996220 the
means are 0.980 / 0.924 / 0.975 for cov95 and 0.854 / 1.053 / 0.830 for ANEES, in the same variant
order (descriptive only).

## Reused seeds (not clean for the new variant; reported only)
On 996101-996140 plus 900 and 993038 (42 seeds):

| variant | RMSE_h | ANEES | cov95 |
|---|---|---|---|
| wheel_stop | 1.126 | 1.030 | 0.946 |
| heading, white bias | 0.920 | 1.264 | 0.898 |
| heading, bias state | 0.889 | 1.051 | 0.937 |

The previously worst seeds improved:

| seed | heading, white bias | heading, bias state | wheel_stop |
|---|---|---|---|
| 996135 cov95 | 0.16 | 0.81 | 1.00 |
| 996140 cov95 | 0.001 | 0.40 | 0.63 |

Seed 993038: RMSE goes 4.768 (wheel_stop) → 1.034 (white) → 0.980 m (state).

## Limits
- This is simulation, with a constant bias whose prior equals the simulated sigma, so it is a best case.
- Heading dies with GNSS, so the gain comes from what was learned before an outage.
- The configuration is separate; defaults are unchanged.
- No V0.8 decision is implied (confirmed_v08 stays false).
