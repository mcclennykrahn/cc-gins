# Whole-scheme audit: split-only startup joint covariance diagnostic

Candidate `scheme_startup_calibration_1796027787853603958`; parent `536fd8d36196e346778fe24de3eb3f9253042787`.
MID_AUDIT. DETECTION remains FAIL; confirmed_v08=false. No estimator change or accuracy promotion.

Read pending_handoff.md, project review.json and completed.md first. HEAD matched origin/main;
only excluded .dsh-prompts/ was untracked. Previous reviewed/pushed stages and negative trials
(including 1b8d013, cd9cbc3, ff0579d) are CLOSED; no inherited tracked unfinished work.

## Error budget measured before edits

Config configs/example_sim.yaml; duration180s, seed900 plus fresh held-outs171001/171002;
t_start30s. Same-epoch posterior IMU-origin errors at10Hz. Outages are half-open [60,90)
and [120,180); recovered terminal180s fix is a separate available epoch. No interpolated
GNSS positions in outages. All signed errors,10s bins, disjoint available intervals,
vertical metrics and segmented GNSS reference are in before/budget.json and CSVs.

|Seed|Segment|H RMSE m|V RMSE m|Max H m|H SSE %|
|---|---|---:|---:|---:|---:|
|900|available|0.886598|0.902407|1.749826|0.639|
|900|outage_60_90|1.488475|0.676636|2.518832|0.899|
|900|outage_120_180|11.016203|0.640390|27.684186|98.462|
|900|overall|7.019110|0.762560|27.684186|100.000|
|171001|available|1.442180|1.277974|2.888073|2.269|
|171001|outage_60_90|5.528075|1.201848|6.528738|16.645|
|171001|outage_120_180|8.627607|1.046303|15.558355|81.086|
|171001|overall|6.057643|1.174838|15.558355|100.000|
|171002|available|0.827693|0.340865|1.445413|11.560|
|171002|outage_60_90|1.258960|0.342865|2.431147|13.350|
|171002|outage_120_180|2.111310|0.310668|3.865173|75.091|
|171002|overall|1.540439|0.329542|3.865173|100.000|

Long-gap dominance is confirmed for seed900 (98.4624% of H SSE). <=1m available accuracy
is a plausible scale, not guaranteed:171001 measures1.442m. Historical supplied7.173m overall
and28m outage maximum remain historical; current seed900 overall is7.019110m and maximum27.684186m.
No additional historical baseline metrics are inferred.

Seed900 time evolution (half-open10s bins; terminal separate):

|Start s|End s|H RMSE m|V RMSE m|
|---:|---:|---:|---:|
|30|40|1.342|1.468|
|40|50|0.793|1.259|
|50|60|0.712|0.692|
|60|70|0.268|0.674|
|70|80|1.581|0.686|
|80|90|2.019|0.670|
|90|100|0.895|0.504|
|100|110|0.775|0.519|
|110|120|0.606|0.389|
|120|130|0.861|0.440|
|130|140|2.153|0.484|
|140|150|3.957|0.604|
|150|160|7.093|0.754|
|160|170|12.995|0.786|
|170|180|22.089|0.693|

## GNSS and unaided INS scale

Code resolves bias units: ccgins/sim.py:208 converts30deg/h to0.000145444rad/s;
:209 converts5mg to0.04905m/s². sim.py:51–60 converts ARW0.3deg/sqrt(h) and
VRW0.1m/s/sqrt(h) by dividing by60; :210–214 scales bias walks with sqrt(dt), white
noise with1/sqrt(dt), and adds speed vibration standard deviations. Defaults also include
bias random walks and vibration. These are not inferred from config comments alone.

Unestimated one-axis bias endpoint scales30/60s: accel22.0725/88.29m;
gyro tilt/gravity6.42063/51.36504m. Approximate full horizontal endpoint prior at20m/s
is33.0824/146.0153m (scripts/audit_drift_prior.py:8–44). These are unaided approximations,
not online posterior targets. Exact-truth-entry, uncorrected-bias INS measurements follow.

|Seed|GNSS H/V RMSE m|INS30 H RMSE/endpoint m|INS60 H RMSE/endpoint m|Mean outage speeds30/60 m/s|
|---|---:|---:|---:|---:|
|900|1.427/2.125|9.458/21.390|42.694/101.889|10.131/8.954|
|171001|1.732/2.242|11.995/26.489|65.318/150.911|17.752/14.418|
|171002|1.483/1.839|14.254/24.604|41.386/89.731|11.752/11.455|

GNSS sigma_h1m is per horizontal axis, sigma_v2m, mp_sigma0.5m, mp_tau30s.
Stationary horizontal/vector and vertical RMS scales including multipath are1.581/2.062m.
Finite correlated draws need not equal them. GNSS reference scores antenna truth;
INS comparison and navigation score IMU origin. Vertical pure INS metrics are in JSON.

## End-to-end correctness and scenario audit

No new production bug established in this round; no invented bug/fix claim.
Verified conventions and remaining limitations:

- Truth/synthesis: ccgins/sim.py:168–197 uses body FLU to local ENU matrices, no quaternion
  convention on this path; :177–194 inverts the discrete mechanization. filters.py:33–45
  uses old-attitude acceleration, second-order position and updated velocity/rotation.
  Default gravity[0,0,-9.81], Earth rate off. Optional Earth/Coriolis paired in synthesis
  and mechanization. Local transport/curvature omitted. Shared integration means exact
  closure is a software test, not independent physical truth validation.
- GNSS: sim.py:218–247 validates noise/lever, rounds rate onto IMU grid, uses actual elapsed
  multipath spacing, adds +R*body_lever and marks outages invalid. filters.py:121–123
  predicts same antenna position; :282–286 invariant Jacobian agrees. No sign/frame/timing
  defect established. Colored multipath is still treated as white by nominal GNSS updates.
- InEKF: filters.py:93–102 subtracts estimated body biases, uses first-order Phi=I+Fdt,
  Qd=GQcGᵀdt. :105–118 Joseph covariance update/reset; :233–255 bias couplings,
  :257–279 group injection/reset, :293–297 physical position covariance,
  :303–318 initial covariance coordinate conversion. First-order noise discretization
  and nominal-speed vibration (:56–66) remain approximations, not newly proved dominant bugs.
- Constraints/observability: pipeline.py:416–421 uses lateral/vertical NHC; truth slip and
  vertical body velocity are small but nonzero (sim.py:170–174). NHC does not directly
  measure forward speed; tilt/bias/yaw separation requires GNSS and excitation.
  Optional ZUPT/odometer paths (pipeline.py:371–399) are off here. No odometer is supplied.
- Startup: pipeline.py:132–158,:276 uses truth-relative initialization and fixed covariance.
  init_seed0 is fixed across scenario seeds: production comparison varies scenario/sensors,
  not independent warm-start draws. scripts/audit_causal_navigation.py:25–48 instead uses
  a presumed stationary prefix and forward-course startup with a diagonal, uncalibrated
  joint prior. Trailing antenna velocity includes acceleration lag/lever motion. Its
  earlier closed transport trial is not reopened or promoted. Assured stop, travel
  direction and mounting metadata are still operational requirements, not inferred facts.
- Outages/scoring: pipeline.py:520–523 skips invalid fixes while propagation/NHC continue;
  :634 onward logs posterior states at the same epoch. t_start30s is honored. No RTS
  smoother is present; offline smoothing would need transitions/cross-covariances and
  separately labelled post-processing metrics. It cannot substitute for online results.

A60s outage at20m/s is1.2km and a reasonable stress test for this IMU grade, not a fair
sub-metre acceptance requirement. vmax20 is a cap; measured speeds above are lower.
Available roughly1–2m H/V is realistic; descriptive H RMSE objectives2m available,
5m30s and15m60s remain engineering screens, not tail guarantees. Seed171001 exceeds
5m short-gap screen. Long-gap sub-metre accuracy needs more independent motion/heading/
velocity information or materially better inertial sensors; these synthetic draws do not
bound field tails. The observed drift alone does not establish a unit/frame defect.

## New work: freeze joint calibration on a separate training split

The outstanding prior-calibration question is advanced without another NHC tweak.
protocol.json was written before generating training/test labels. Training171101–171132;
held-out171201–171232; each is a new scenario/sensor draw. Sensor-only selection and mean
are frozen before truth labels are accessed (scripts/audit_startup_prior.py:75–87).
Errors are physical nav attitude/v/p and additive body bias, not invariant coordinates.
One error vector per available independent run; refused runs remain in attempted counts.

New scripts/audit_startup_calibration.py:48–62 rejects overlapping seeds/configuration/
coordinate mismatch, validates errors and positive definite priors, fits only training
standardized uncentered second moments. The frozen rule is S=0.5I+0.5 mean(zzᵀ),
z=L0^-1 error. For a future diagnostic physical prior use L0 S L0ᵀ; this round does not
inject it into navigation. No mean correction or shrinkage search. Held-out Gaussian
negative log score differences include log determinant, so merely inflating uncertainty
is penalized. Tests independently compute score differences and poison held-out labels
to verify fitted model independence; corrupt/overlapping splits are rejected.

Training starts: 31/32; held-out starts: 32/32. Held-out joint NEES/dof original=0.485959, frozen-calibration=0.590840. Both nominal95 ellipsoids contain32/32 held-out errors. Mean Gaussian negative log score delta=-2.186449 nats/run (negative favors fitted model).

This is a descriptive held-out likelihood improvement, not calibrated95% reliability:
NEES remains below1 and no tail confidence claim is warranted. Training1/32 refusal is
not assigned a navigation error. A prior fit alone cannot change refusal service rates.
The stop/direction protocol and simulator-conditioned distribution remain limitations.
No estimator accuracy or DETECTION improvement is claimed.

## Before/after, review and residual plan

Production before/after budgets and signed traces on900/171001/171002 are byte-identical;
validation.json records SHA256 hashes. All per-segment before/after values equal the table
above. No production/config changes and no fitted prior is promoted. New covariance code
is offline only; navigation with the fitted prior still needs an explicitly separate
experiment and untouched validation split. Current training/test seeds are now opened.

Residual plan: freeze operational startup stop/direction/mount inputs; evaluate the frozen
joint prior in sensor-start navigation with service denominators and full joint covariance
checkpoints on fresh seeds. Compare original and fitted priors with identical epochs and
sensor streams. Validate matched-speed/entry-maneuver outage tails on independent field
recordings; simulation shares mechanization. Only then consider process/multipath or
constraint changes. Optional RTS metrics must remain separate. DETECTION remains FAIL.
Honest MID_AUDIT; full operational/field evidence remains insufficient, not an execution block.

Reproduce with OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 and
/tmp/ccgins-accuracy-venv/bin/python:
- -m scripts.audit_scheme --out OUTPUT --seeds 900 171001 171002
- -m scripts.audit_startup_prior --out train.json --seeds 171101 ... 171132 (all consecutive integers)
- -m scripts.audit_startup_prior --out test.json --seeds 171201 ... 171232 (all consecutive integers)
- -m scripts.audit_startup_calibration --train train.json --test test.json --out calibration.json
- -m pytest -q

External artifacts: /workspace/ccgins-v08/results/cc_scheme_audit/lever_startup_1796027787853603958/
(the directory retains its initial working label; protocol.json identifies the final candidate).
Independent review and final regression are recorded in the delivery manifest and external reviews.

Validation: full regression577 passed in82.91s; new focused tests10 passed. Independent code review PASS, including a separate non-diagonal, run-varying-prior direct Gaussian score check (agreement within1.24e-14); adjacent startup-prior/service tests16 passed. Evidence review follows before commit.
