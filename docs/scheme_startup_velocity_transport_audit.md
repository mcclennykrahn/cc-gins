# Startup velocity covariance and whole-scheme audit

Candidate `startup_velocity_1796278612481853536`, parent `64bc961`.
Whole scheme remains MID_AUDIT; DETECTION FAIL, confirmed_v08=false.

The unfinished startup covariance change is completed here. Startup constructs
`v_now = R_now * [u,0,0]` (ccgins/startup.py:325), but the parent treated its
velocity error as independent of attitude. A common physical navigation-frame
attitude error gives `dv = -skew(v_now)*dtheta`. The joint covariance transport
at ccgins/startup.py:366–370 now includes this derivative, preserving the
existing antenna-to-IMU position transport and generating velocity/position
cross covariance. This is a proven first-order geometry omission, not a claim
that the approximate source prior is fully calibrated.

Centered finite differences and a nonlinear common-rotation Monte Carlo check
the geometry. Both ESKF and InEKF must recover the same body-velocity covariance,
with common attitude uncertainty canceling from that observation. The full
filter coordinate conversions remain in ccgins/filters.py:428–444.

The source residual remains conservative and approximate: GNSS course/fix
correlation, projected forward-speed/tilt coupling, lever-rate correction and
acceleration/bias correlations need a joint source estimator. This change does
not establish 95% coverage or improve startup acceptance criteria.

Reproduce native and sensor-only paired evidence from parent and candidate:

```sh
python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 1000001 1000002 --out /tmp/native
python -m scripts.audit_startup_lever --seeds 900 1000001 1000002 --out /tmp/sensor
python -m pytest tests/test_startup_velocity_transport.py -q
```

The existing sensor evidence runner retains its historical name; it measures
current sensor startup without changing the scenario. Both arms use 180 s,
100 Hz IMU, t_start=30 s, and identical seeds. Full segment H/V metrics, time
bins, GNSS-only noise, exact-entry unaided INS comparisons, source covariance,
paired trace comparisons, independent review, regression, and the residual
plan are archived under
`/workspace/ccgins-v08/results/cc_scheme_audit/startup_velocity_1796278612481853536/`.
See report.md there for the measured error budget and current end-to-end audit.
No smoothing is included. No accuracy promotion or V0.8 claim is made.

Fresh native seed900 H RMSE available/30s/60s is0.866504/1.612060/11.057185m, with98.3498% of H SSE in the long gap. Native traces are exact on all three paired seeds. Sensor-startup final-gap H changes10.391867→10.395905,2.503742→2.538891,0.722632→0.777785m; overall H also worsens on all three. Timely service remains3/3. Retain this as a geometry correction only; no accuracy gain is claimed.
