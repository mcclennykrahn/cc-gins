# Batch IMU timing and outage error attribution

The measured [scheme budget](../gnss_timestamp_contract/report.md) gives paired horizontal and vertical errors, ten-second bins, antenna GNSS residuals, pure INS drift, target ranges, and the end-to-end equation audit. Both timing guards reproduce every field of that budget and every signed error sample for 900, 134001 and 134002. The historical baseline of 7.173489 m belongs to cfad161. The current parent scores 7.019110 m.

| Seed | Available H/V RMSE (m) | 30 s gap H/V | 60 s gap H/V | Overall H/V | Share of all horizontal squared error in [150,180) | In [170,180) |
|---|---:|---:|---:|---:|---:|---:|
|900|0.887 / 0.902|1.488 / 0.677|11.016 / 0.640|7.019 / 0.763|95.62%|65.98%|
|134001|1.141 / 0.343|1.977 / 0.228|6.125 / 0.503|4.037 / 0.398|91.28%|55.82%|
|134002|1.088 / 0.741|1.600 / 0.091|1.785 / 0.974|1.503 / 0.775|11.64%|0.85%|

Entries apply before and after. The denominator for each share is the sum of squared east and north errors over all 1,501 logged epochs from 30 through 180 s. Numerators use half-open windows to exclude the reacquisition fix. Seed 900 accumulates two thirds of its squared error in the last ten seconds alone. The second held-out drive shows why that pattern cannot be assumed for every 60 s gap.

At 116271a, ccgins/pipeline.py:302–306 propagated gyro and accelerometer row k using the reference period, then labeled the estimate with reference epoch k+1. It never consulted the supplied IMU timestamps or period. A one-sample shift therefore silently paired different physical epochs; GNSS grid validation alone could not detect it. The new check at ccgins/pipeline.py:168 and its call at :225 validate the fixed reference grid, sample period, interval starts and measurement dimensions before any update. The final sample is optional because N epochs span N−1 complete intervals. Both representations produce identical navigation results. The fixed-grid batch loader and asynchronous streaming API have separate timing contracts.

For reproduction, run the command in the linked scheme budget at each revision and compare budget.json and all three CSVs. The delivery contains the full output outside git. No estimator tuning or backward smoothing was used. Operational cold-start alignment, colored-noise calibration and held-out tail validation remain open. DETECTION remains FAIL and confirmed_v08 remains false.
