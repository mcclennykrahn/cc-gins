# Default change: colored GNSS error states on in the reference scenario

**Change.** `configs/example_sim.yaml` now sets `filter.gnss_colored: true`. The filter adds
three Gauss-Markov GNSS error states that use the scenario's own `mp_sigma` and `mp_tau`.
The pre-change file is kept unchanged as `configs/example_sim_white.yaml` (frozen legacy
baseline). Each audit script that reproduces committed evidence now defaults to it (45
scripts re-pointed), so no historical result changes meaning.

The library default `Config.gnss_colored` stays `False`. These states need a scenario
multipath model (sigma > 0, tau > 0) and a 15-state replay contract that real-data
scenarios (KITTI, i2nav) do not define. The wheel configs already had it on.

## Seed-900 baseline: OLD numbers stay recorded; NEW is labelled

| seed 900 (CLI, `--config`) | available | gap 60-90 | gap 120-180 | overall | max | ANEES |
|---|---|---|---|---|---|---|
| OLD `example_sim_white.yaml` (historical, pre-change) | 0.887 | 1.488 | 11.016 | 7.019 | 27.684 | 2.189 |
| NEW `example_sim.yaml` (colored default) | 0.867 | 1.612 | 11.057 | 7.049 | 27.844 | 1.008 |

On seed 900 the change is slightly worse: +0.03 m overall and +0.12 m in the 30 s gap. It
was adopted for consistency, not for accuracy on this seed.

## Why (paired, same draws; horizontal RMSE m; white -> colored)

| set | overall pooled (median) | gap 60-90 | gap 120-180 | NEES/3 | cov95 |
|---|---|---|---|---|---|
| dev 16 | 4.158 -> 4.020 (3.544 -> 3.526) | 4.584 -> 4.547 | 5.630 -> 5.393 | 1.629 -> 0.822 | 0.832 -> 0.978 |
| held-out 993001-040 | 5.500 -> 5.510 (3.565 -> 3.449) | 5.320 -> 5.424 | 7.773 -> 7.757 | 1.728 -> 0.891 | 0.800 -> 0.969 |

* Accuracy is neutral on held-out (+0.01 m pooled, -0.12 m median).
* Consistency improves a lot. The white model is overconfident (NEES/3 about 1.7, cov95
  0.80 against a nominal 0.95). The colored model is close to nominal, slightly
  conservative.
* An honest covariance is a prerequisite for the integrity and detection work, so it is the
  better default.

## Compatibility
* The along-track replay audit now replays the core 15x15 marginal. Colored states enter
  only GNSS updates, none of which happen inside an outage, and the NHC Jacobian is zero on
  them, so the core trajectory and gains are unchanged.
* The replay test still reproduces production (`test_unmodified_replay_...`).
* No V0.8 claim; DETECTION is unchanged.
