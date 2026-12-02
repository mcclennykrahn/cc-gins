# Resumed whole-scheme audit delivery

Candidate `scheme_resume_1796248942518371420` closes the genuinely unfinished `maneuver_transfer_1796245005113753212` candidate. Exposure/antenna work was closed at bffc942; earlier negative trials remain closed. New work in this turn: independent code review, full regression, fresh seed-900 replay and two fresh held-out budgets. The resumed candidate supplies a proven runtime fix and a failed structural accuracy hypothesis. Whole-scheme status remains MID_AUDIT; DETECTION FAIL; confirmed_v08=false.

## Fresh online budget

Exact example_sim.yaml, duration 180 s, scoring from 30 s, same-epoch IMU origin; half-open outages. H / V RMSE in metres. This is a fresh after-fix replay, not a newly claimed baseline. Matched before/after on seeds 900,999901,999902 is in the resumed candidate report and evidence; those traces are byte-identical.

|Seed|Available|30 s gap|60 s gap|Overall|Long-gap H SSE share|
|---|---:|---:|---:|---:|---:|
|900|0.866504 / 0.803878|1.612060 / 0.542102|11.057185 / 0.597053|7.049255 / 0.678215|98.350%|
|1002201|0.679474 / 0.460797|1.084362 / 0.182006|5.541229 / 0.130232|3.562833 / 0.313717|96.692%|
|1002202|0.912043 / 0.445214|0.787698 / 0.323039|3.282486 / 0.286582|2.182679 / 0.364763|90.406%|

## Calibration evidence

Descriptive posterior coverage and normalized horizontal ANEES (mean NEES/2), with correlated epochs; these are not independent confidence trials. No calibration claim follows from three trajectories.

|Seed|Available coverage / ANEES|30 s coverage / ANEES|60 s coverage / ANEES|
|---|---:|---:|---:|
|900|1.0000 / 1.0178|1.0000 / 0.3091|1.0000 / 1.3697|
|1002201|1.0000 / 0.4000|1.0000 / 0.2547|1.0000 / 0.3895|
|1002202|0.9983 / 0.8913|1.0000 / 0.0926|1.0000 / 0.9326|

## Audit outcome and limits

The detailed carried-forward report resolves bias units from sim.py:208–209 (deg/h and mg), ARW/VRW from sim.py:51–60, frames, integration, GNSS antenna/multipath/timing, InEKF noise and Jacobians, constraints, startup, outage handling and lack of smoothing. It gives GNSS-only and pure-INS measured comparisons, versus-time metrics, and realistic conditional targets. Its only newly fixed proven bug is delayed-start TCN input-window mismatch at pre-fix pipeline.py:491–495 and learning.py:64–75,156–160. Fix at pipeline.py:422–432,494–503 waits for aligned raw/attitude histories. Independent review of exact code PASS; no new sign/unit defect established by this bounded inspection.

The fresh replay confirms long-gap dominance on all three runs. The runtime fix changes no default NHC navigation, and cannot be claimed as improved positioning accuracy or alignment acceptance. The structural maneuver intervention failed on frozen confirmation seed1001201 and is CLOSED_UNPROMOTED. No threshold lowering, new sensor, smoothing, default tuning, or V0.8 claim. Remaining work: pre-gap forward-speed/bias observability, deployable sensor startup service, held-out joint NEES/NIS calibration, matched-speed independent field tails, and unchanged DETECTION/HPL gaps. See the detailed report and residual_plan.json.

## Evidence

- Detailed audit and matched before/after: ../maneuver_transfer_1796245005113753212/report.md
- Fresh reproducible budget: budget/budget.json (plus signed errors, outside git)
- Independent code review: ../maneuver_transfer_1796245005113753212/reviews/independent_final.md
- Full regression: ../maneuver_transfer_1796245005113753212/pytest_final.txt
