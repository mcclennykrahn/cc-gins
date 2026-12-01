# divergence_refusal: refuse diverging GNSS-outage solutions on real i2Nav data (pre-registered)

Protocol: `protocol.json`, written after a train-half-only exploration and before any test-half run.
Data: real i2Nav drive, 4 IMUs, folds A/B with train and test halves.
- Outage layout: 30 s and 60 s outages, offsets 50/80/110/140 s, 60 s RTK gap.
- 864 outages in total: 432 train, 432 test.
- Mount and NHC calibration is truth-free on the train half.
- Commands:
  - `scripts/divergence_monitor.py --halves train test --jobs 5 --out outages.json`
  - `scripts/evaluate_refusal.py outages.json --out refusal_eval.json`

## Negative finding (train exploration)
The NHC innovation monitor does not work as a divergence detector. The windowed NHC NIS/2 is:
- 0.04-0.22 for ICM20602 outages ending 35-147 m off;
- about 0.05 (median) for healthy outages.

NHC only sees lateral and vertical velocity, and those stay consistent while along-track and bias
errors run away. Same windows on the other three IMUs end within 1-22 m, so the divergence is
specific to this sensor.

## Rule (frozen)
- Protection radius: PL = k · 3.717 · σ_max, where σ_max is the largest eigenvalue of the
  horizontal position covariance and 3.717 = sqrt(χ²₂(0.999)).
- Alert limit: AL = 20 m.
- Output is refused, latched until GNSS returns, from the first 1 Hz epoch where PL ≥ AL.
- k is the smallest value in {1, 1.5, 2, 3, 4, 6} with zero misleading epochs (unrefused error ≥ AL)
  on the train halves.

## Results on test halves (run once)
Selected k: ICM20602 1.0, ADIS16460 1.5, ADIS16465 1.0, i300 1.0. Every IMU had zero misleading
epochs on train.

| IMU | k | refused / 108 | MI outages | outages reaching ≥20 m | caught before reaching 20 m | median lead s | availability |
|---|---|---|---|---|---|---|---|
| ICM20602 | 1.0 | 52 | **0** | 12 | 12 | 11.5 | 0.763 |
| ADIS16460 | 1.5 | 36 | **0** | 2 | 2 | 10.5 | 0.891 |
| ADIS16465 | 1.0 | 15 | **0** | 0 | 0 | - | 0.979 |
| i300 | 1.0 | 14 | **0** | 1 | 1 | 8.0 | 0.975 |

All four IMUs PASS the pre-registered criterion: zero misleading outages on the test half. Note that
ADIS16460 with raw covariance (k=1) would have had 1 MI outage (4 epochs), which is why k=1.5 was
selected on train.

### Cost (honest)
- **ICM20602, 60 s outages:** all 46 are refused. 35 of those never reached 20 m. Epoch availability
  is 0.608. In practice the rule says "this IMU cannot be trusted past about 30-40 s without GNSS",
  and it has no skill at picking which 60 s outage will diverge.
- **ICM20602, 30 s outages:** 6/62 refused, availability 0.995.
- **ADIS16460, 60 s outages:** 35/46 refused, 33 of them never bad.
- **i300 and ADIS16465, 60 s outages:** 14-15 refused, availability about 0.96.

The rule is a covariance alert limit, not a discriminating divergence detector. It stays safe here
because the filter's σ grows enough before the error does.

## Limits
- This is one drive, and the outages are not independent.
- It does not certify integrity and makes no probability claim.
- AL = 20 m was fixed a priori.
- Only divergences whose covariance grows can be caught. Overconfidence (end NEES up to 23 on
  ICM20602) is absorbed by the 99.9% factor and is not modelled.
