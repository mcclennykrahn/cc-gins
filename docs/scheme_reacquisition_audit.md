# Horizontal accuracy after GNSS returns

The online IMU-origin position error on the 180 s example, scored from 30 s, gives the following segment budget. Values are horizontal / vertical RMSE in metres. The earlier full budget and its independent review are recorded at commit b8306e8.

|Seed|GNSS available|60–90 s outage|120–180 s outage|Overall|
|---:|---:|---:|---:|---:|
|900|0.887 / 0.902|1.488 / 0.677|11.016 / 0.640|7.019 / 0.763|
|124001|0.799 / 0.450|6.557 / 0.122|2.507 / 0.330|3.371 / 0.357|
|124002|1.256 / 0.786|2.631 / 0.842|7.067 / 0.582|4.688 / 0.724|

On seed 900 the final gap contributes 98.46% of horizontal squared error, peaking at 27.684 m. Across 32 independent warm-start runs it contributes a majority in 21. Available-segment horizontal RMSE has a median of 0.970 m and reaches 1.696 m. The 30 s and 60 s gap medians are 2.547 m and 3.374 m, with empirical 90th percentiles of 8.382 m and 7.181 m. These are distribution-specific planning scales. On seed 900 raw GNSS with multipath gives 1.427 / 2.125 m. Truth-initialized unaided INS ends the two gaps at 21.39 m and 101.89 m horizontal error.

## Recovery after the 30 s gap

For each saved online trace, we searched [90,120) s for the first ten consecutive 10 Hz samples with radial horizontal error at most 1 m. Each row counts runs whose qualifying window *started* by the given delay from the returning fix. Qualification requires the sample 0.9 s after the start. This offline truth-based diagnostic does not tell the online receiver when it can trust its position.

|Start delay|Runs out of 32|Marginal exact 95% interval|
|---:|---:|---:|
|0 s|10|16–50%|
|1 s|17|35–71%|
|5 s|27|67–95%|
|10 s|31|84–100%|
|29 s (last possible start)|31|84–100%|

One run never achieved the criterion before GNSS disappeared again. A qualifying run can subsequently exceed 1 m. The example ends at the returning 180 s fix, so it provides no corresponding recovery-duration measurement for the 60 s outage. This exploratory analysis reuses the 32 previously opened traces. The intervals are marginal for each deadline under the synthetic run distribution. None establishes a deployment reliability target.

Run `python -m scripts.audit_reacquisition <ensemble-directory> <output.json>` from the repository root. The input files are the retained trace_124101 through trace_124132 NPZ files produced by the independent outage-tail study.

[Whole-scheme equations, source lines, units, scenario limitations, drift estimates and held-out budgets](scheme_independent_outage_tails_audit.md)

## Remaining work

The filter starts from a truth-relative prior. Causal initial heading requires observable horizontal movement or independent heading information. Before changing online equations, specify cold-start acceptance and measure first observable heading, time to alignment and subsequent segment error on fresh seeds. Separately compare pre-gap covariance calibration under paired multipath and constraint models on an unopened split. The recovery study establishes neither a new production bug nor grounds for tuning NHC or adding a smoother. DETECTION remains FAIL and confirmed_v08 remains false.
