# Batch GNSS epoch association and measured scheme budget

The parent e897946 was reviewed and pushed. The fresh error budget uses configs/example_sim.yaml at 180 s, 100 Hz and t_start=30 s, with native alignment seed 0. Scenario/sensor seeds 134001 and 134002 are held out. All paired budget fields and signed time traces match exactly after adding the input guard. The historical cfad161 measurements were 7.173489 m overall and a 28.257610 m peak in the 60 s outage (results/cc_scheme_audit/report.md).

| Seed | Segment | Before = after H RMSE (m) | Before = after V RMSE (m) | H squared-error share | Peak H (m) |
|---:|---|---:|---:|---:|---:|
|900|outage_60_90|1.488475|0.676636|0.899%|2.518832|
|900|outage_120_180|11.016203|0.640390|98.462%|27.684186|
|900|available|0.886598|0.902407|0.639%|1.749826|
|900|overall|7.019110|0.762560|100.000%|27.684186|
|900|available_30_60|0.989350|1.185786|0.397%|1.749826|
|900|available_90_120|0.767795|0.474157|0.239%|1.185119|
|900|terminal_available|1.386857|0.378029|0.003%|1.386857|
|134001|outage_60_90|1.976635|0.227602|4.791%|4.159223|
|134001|outage_120_180|6.125333|0.503121|92.010%|12.363085|
|134001|available|1.141258|0.343024|3.199%|2.030491|
|134001|overall|4.037361|0.398311|100.000%|12.363085|
|134001|available_30_60|1.146393|0.423977|1.611%|1.711553|
|134001|available_90_120|1.134367|0.233190|1.578%|2.030491|
|134001|terminal_available|1.575585|0.690483|0.010%|1.575585|
|134002|outage_60_90|1.600183|0.090963|22.654%|2.120394|
|134002|outage_120_180|1.785124|0.973759|56.385%|2.889877|
|134002|available|1.087519|0.741308|20.962%|2.079359|
|134002|overall|1.503045|0.775060|100.000%|2.889877|
|134002|available_30_60|1.127976|0.586917|11.256%|2.079359|
|134002|available_90_120|1.046545|0.867723|9.690%|1.599238|
|134002|terminal_available|0.724801|1.023568|0.015%|0.724801|

| Seed | GNSS-only H / V RMSE (m) | 30 s raw INS H RMSE / endpoint H / endpoint V (m) | 60 s raw INS H RMSE / endpoint H / endpoint V (m) |
|---:|---:|---:|---:|
|900|1.427 / 2.125|9.458 / 21.390 / 37.583|42.694 / 101.889 / 160.128|
|134001|1.715 / 2.221|10.031 / 20.584 / 24.857|24.262 / 44.084 / 75.774|
|134002|1.654 / 2.206|13.946 / 31.336 / 6.904|33.817 / 57.377 / 48.489|

| Seed 900 time (s) | H RMSE (m) | V RMSE (m) |
|---:|---:|---:|
|30–40|1.342|1.468|
|40–50|0.793|1.259|
|50–60|0.712|0.692|
|60–70|0.268|0.674|
|70–80|1.581|0.686|
|80–90|2.019|0.670|
|90–100|0.895|0.504|
|100–110|0.775|0.519|
|110–120|0.606|0.389|
|120–130|0.861|0.440|
|130–140|2.153|0.484|
|140–150|3.957|0.604|
|150–160|7.093|0.754|
|160–170|12.995|0.786|
|170–180|22.089|0.693|

GNSS-only scores at the antenna including multipath. The online filter scores the IMU origin against same-epoch truth. Outages are half-open [60,90) and [120,180). The 180 s fix can affect only its own online posterior and is shown separately. Raw INS starts at exact truth with unknown turn-on biases and receives no aiding.

At ccgins/sim.py:51–58,208–215, ARW 0.3 deg/√h becomes 8.72665e-5 rad/√s, VRW 0.1 m/s/√h becomes 0.00166667 m/s/√s, gyro turn-on sigma 30 deg/h becomes 1.45444e-4 rad/s, and accel turn-on sigma 5 mg becomes 0.04905 m/s². One-axis 30/60 s scales are 22.073/88.290 m for accelerometer bias (bT²/2), 6.421/51.365 m for gyro bias through gravity (gbT³/6), 0.158/0.447 m for VRW, and 0.944/5.338 m for ARW. The small-angle scales omit vibration, maneuvers and bias estimation. GNSS sigmas are 1 m per horizontal axis, 2 m vertical, and 0.5 m per multipath axis, for stationary expectations of 1.581 m radial / 2.062 m vertical. The realized tracks differ because multipath starts at zero and is correlated.

Seed 900's 60 s gap contributes 98.462% of horizontal squared error. About 1 m horizontal RMSE with GNSS is a plausible warm-start target. Prior independent ensemble medians are 0.934 m available, 2.526 m over 30 s and 5.089 m over 60 s; planning ranges of about 1–1.5 m, 2–6 m and 5–15 m, respectively, allow for varied drives. The ensemble includes excursions outside those ranges and does not calibrate tails. A 60 s gap is a fair online stress test at a 20 m/s speed cap (up to 1.2 km); seed 900 averages about 9 m/s in the gap. Warm-start synthetic vertical RMSE is generally around or below 1 m in the gaps with NHC, and can be materially larger without vertical aiding.

## Correctness findings

- Batch GNSS association at e897946:ccgins/pipeline.py:253 silently truncated noninteger indices, overwrote duplicates and ignored timestamp disagreements. A stale/future-tagged row could therefore alter the state at the wrong epoch. The guard at ccgins/pipeline.py:168–180 rejects malformed, duplicate, out-of-range and mistimed entries before propagation; it allows index zero for compatibility and checks all rows against the 1e-7 s absolute grid tolerance. The simulator emits indexed timestamps at ccgins/sim.py:231–234 and the I2Nav loader explicitly snaps to the grid at ccgins/data/i2nav.py:132–137. Streaming remains a separate asynchronous contract. Default GNSS updates are unchanged.
- Truth and IMU mechanization at ccgins/sim.py:174–197 and ccgins/filters.py:33–46 are discrete inverses: acceleration uses old attitude, position uses second-order acceleration and attitude composes the gyro increment. Frames are ENU and FLU; rotations are body-to-navigation matrices (ZYX construction), so no quaternion ordering applies. Synthetic flat gravity and default disabled Earth rate are consistent with the mechanization. The optional fixed Earth/Coriolis model omits curvilinear transport.
- GNSS uses the same positive body-frame lever in synthesis and updates (ccgins/sim.py:243–244, ccgins/filters.py:122–124). Multipath is AR(1) at actual grid cadence (ccgins/sim.py:238–242); the default filter covariance uses white noise (ccgins/pipeline.py:222). Color and recovery correlations remain model limitations. Invalid fixes are skipped and propagation continues (ccgins/pipeline.py:463 onward).
- InEKF uses right-invariant errors with additive body bias states (ccgins/filters.py:233–293), first-order Phi/Qd and Joseph update with reset (ccgins/filters.py:93–120). Previous finite-difference and full-state consistency results stand. Prior trajectory-dependent consistency results do not justify blanket Q inflation. Maneuvers and GNSS position aid bias estimation; straight NHC-only motion lacks independent forward speed and absolute yaw observations.
- NHC assumes near-zero lateral and vertical velocity (ccgins/pipeline.py:330–365) while simulation has slip and vertical motion (ccgins/sim.py:170–174). Example ZUPT and odometry are off. No NHC sigma change was made. The truth-relative initialization and mapped covariance at ccgins/pipeline.py:132–158 and ccgins/filters.py:303 onward model a warm start. They leave causal cold-start alignment open.
- The online pipeline has no backward pass. Any optional RTS experiment needs a separate offline metric and can use future reacquisition only in that offline metric. This round leaves the online estimator equations intact.

## Remaining work

Operational alignment with explicit refusal and uptime scoring, joint noise calibration with colored-GNSS and motion-model controls, and independent outage-tail validation still require evidence. The epoch guard resolves a correctness defect on malformed inputs. It does not improve the nominal outage budget. DETECTION remains FAIL and confirmed_v08=false.

## Reproduction and regression

Run the following from the repository root at e897946 and at the timestamp-guard
revision with distinct output directories. Compare budget.json and the three
signed error traces byte for byte. The recorded hashes are in paired_validation.json.

```sh
OPENBLAS_NUM_THREADS=1 python -m scripts.audit_scheme --out OUTPUT --seeds 900 134001 134002
OPENBLAS_NUM_THREADS=1 python -m pytest -q
```

Full regression passed, 445 tests in 93.59 s. Independent code review passed
with 114 targeted tests and additional direct checks. Six temporary-directory
cases could not start in the reviewer's read-only sandbox and passed in the
full regression.
