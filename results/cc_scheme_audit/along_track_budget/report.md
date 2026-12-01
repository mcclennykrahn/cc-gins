# Along-track long-outage error budget (diagnostic)

Status: diagnostic only. No truth enters the filter. DETECTION=FAIL, confirmed_v08=false.

Method (`scripts/audit_along_track.py`): run production `configs/example_sim.yaml` once per seed
with covariance logging; take the logged posterior (R, v, p, bg, ba, full P) at each outage entry
and replay the same IMU samples and the same 10 Hz lateral/vertical NHC updates through the
outage. The unmodified replay reproduces production **exactly (max |Δp| = 0.0 m on all 32
outages)**. Counterfactual replays then replace single entry-state components with truth
(oracle; not deployable) to apportion the outage error. Scores here use epochs strictly inside
the outage (entry epoch excluded), so seed 900 long-gap H is 11.025 m here vs 11.016 m in the
production budget, which includes the t=120 s epoch.

Seeds: 900, 180001, 180002 and development seeds 881001–881013 (16 drives, 32 outages).
Full numbers: `budget.json`, table: `summary.txt`.

## Seed 900, final 60 s gap (H RMSE 11.025 m: along 10.647 m, cross 2.865 m)

Entry-state errors vs filter 1σ: forward speed −0.008 m/s (σ 0.074); accel bias
[−0.0051, 0.0057, −0.0079] m/s² (σ ≈ 0.004–0.005); gyro bias [−13.1, −8.4, 13.4] deg/h (σ 5.6–9.3);
yaw −0.30° (σ 0.20°).

| Truth substituted at entry | H RMSE m | Along m | Cross m | End H m |
|---|---:|---:|---:|---:|
| none (production replay) | 11.025 | 10.647 | 2.865 | 27.68 |
| forward speed | 11.091 | 10.713 | 2.872 | 27.77 |
| full velocity | 10.631 | 10.224 | 2.912 | 26.83 |
| forward accel bias | 7.424 | 6.862 | 2.832 | 19.34 |
| accel bias (3 axes) | 6.623 | 5.992 | 2.821 | 17.57 |
| gyro bias (3 axes) | 6.989 | 6.599 | 2.303 | 16.52 |
| yaw | 10.673 | 10.617 | 1.091 | 27.29 |
| vel + biases + attitude | 3.562 | 3.535 | 0.433 | 8.84 |
| everything incl. position | 3.304 | 3.304 | 0.045 | 8.53 |

## Across 16 drives (pooled RMS over seeds of per-outage H RMSE)

| Substituted | 30 s gaps | 60 s gaps |
|---|---:|---:|
| none | 4.592 | 5.635 |
| forward speed | 3.559 | 5.291 |
| accel bias | 5.213 | 4.944 |
| gyro bias | 4.068 | 5.057 |
| vel + biases + attitude | 2.171 | 3.486 |
| everything | 1.923 | 3.292 |

## Findings

1. Forward speed at entry is not the problem (seed 900: −0.008 m/s). The long-gap along-track
   drift comes from **bias errors at entry**: accel bias (direct) and x/y gyro bias (tilt → gravity
   leakage, ∝ T³). Each alone explains ~35–40% of seed-900 H RMSE; together with attitude ~68%.
2. Entry bias errors are consistent with the filter covariance (normalized RMS over 32 outages:
   accel [0.84, 0.80, 1.20], gyro [1.18, 0.95, 1.03]). The filter is not overconfident about biases,
   so there is no "free" gain from re-weighting; seed 900's 1.2–2.3σ errors are an unlucky but
   plausible draw.
3. Even with a perfect entry state, in-outage noise (speed-proportional vibration + accel bias
   random walk 0.05 mg/√s) leaves ~3.3 m H RMSE on 60 s gaps (seed 900: 3.30 m, end 8.5 m).
   That is the floor for this IMU + GNSS + NHC sensor set without another forward-speed source.
4. Substituting one component often makes things worse (errors partly cancel), so single-state
   "fixes" are not a sound target.

Implication: within the current sensor set, gains must come from estimating biases better before
the gap (more information), not from re-tuning. The cheapest physically justified model fix —
modelling the correlated GNSS error that currently corrupts velocity/bias estimates — is
evaluated in `../colored_gnss/`. A forward-speed sensor (wheel odometer) is the only route
to break the ~3.3 m in-outage floor and must be a separately labelled configuration.
