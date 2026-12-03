# Sensor-startup antenna covariance transport

Candidate `startup_lever_1796265234326461761`, parent `5fc09d1`.
Whole scheme remains MID_AUDIT; DETECTION FAIL, confirmed_v08=false.

Sensor startup estimates IMU position as `fix - R*lever`, but previously
assigned antenna measurement variance directly to that position and omitted
attitude/position correlation. In physical true-minus-estimate nav coordinates,
linearization gives `dp = dantenna + skew(R*lever)*dtheta`. Apply that full
covariance congruence before `make_filter` converts error coordinates.
Finite-difference geometry, nonlinear Monte Carlo, zero lever, and both
ESKF/InEKF antenna measurement Jacobians check the transport independently.

This preserves the existing approximate source prior. Shared GNSS course/fix
errors, velocity-direction and tilt/bias correlations still require a joint
startup model; this correction does not establish nominal coverage.

Fresh native example_sim seed900 H RMSE available/30s-gap/60s-gap is
0.866504/1.612060/11.057185 m. The final gap holds 98.3498% of H SSE;
overall H RMSE is 7.049255 m and final-gap maximum is 27.843559 m.
These current measurements are distinct from the supplied historical 7.173 m.
Default configuration uses GNSS colored-error states and truth-perturbed warm
startup. Sensor-only availability is a separate experiment.

Paired native traces are exactly unchanged on 900/999991/999992.
Sensor-only timely availability is 3/3 in both arms. Its H RMSE in the final
gap changes 10.390790→10.391867, 2.965780→2.970958,
1.161879→1.162878 m respectively. Other segment effects are mixed; no accuracy
promotion. The dominant forward-speed/accelerometer-bias observability problem
remains open. No RTS smoothing is included.

Reproduce paired arms from the parent and candidate respectively:

```sh
python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999991 999992 --out /tmp/native
python -m scripts.audit_startup_lever --seeds 900 999991 999992 --out /tmp/sensor
python -m pytest tests/test_startup_lever.py -q
```

The sensor evidence runner is added by this candidate and must be copied to the
parent checkout to measure that arm. Full per-segment H/V, time bins, unaided
drift, review and residual plan are archived under
`/workspace/ccgins-v08/results/cc_scheme_audit/startup_lever_1796265234326461761/`.
