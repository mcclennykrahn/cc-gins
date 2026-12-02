# Whole-scheme re-examination: bias dynamics

Candidate bias_dynamics_1796190273806089944, parent 847e362. MID_AUDIT; negative accuracy experiment, not a navigation promotion. DETECTION FAIL; confirmed_v08=false.

## State reconciliation and scope

Direction and pending handoff read before coding. Repository matches origin/main, with only excluded .dsh-prompts dirt. review.json is the project manifest. Exposure/antenna work is CLOSED by bffc942 and subsequent deliveries, not still dirty. Existing unpromoted trials remain CLOSED. Latest forward_sensor delivery was reviewed/pushed. No prior Stage3 evidence was removed. No docs/target deletions or other-repository edits.

First new measurement: configs/example_sim.yaml, seed900 and held-outs998301–998304, duration180s,dt0.01,t_start30s. Current config has colored GNSS enabled; historical supplied7.173m/28m is not relabeled as the current result. before/budget.json retains H/V segment metrics,10s bins, GNSS-only antenna accuracy, truth-initialized pure INS, theoretical priors, realized exposure and consistency. Scoring: same-epoch posterior position at IMU origin,100ms logs; outages half-open[60,90),[120,180);180s valid GNSS is a separate terminal available sample. No interpolation through GNSS outages. Warm truth-perturbed initialization with init_seed0 is a benchmark assumption, not deployable startup.

## Correctness, units and limitations (current source references)

No newly demonstrated production correctness bug in this round; no speculative navigation fix. Existing tested simulator and filter are re-examined below; prior fixes are not new accomplishments.

- sim.py:1–17,33–60,199–215: ENU navigation and FLU body.30deg/h converts to1.45444e-4rad/s;5mg to0.04905m/s². ARW0.3deg/sqrt(h) converts to8.72665e-5rad/sqrt(s);VRW0.1m/s/sqrt(h) to0.00166667m/s/sqrt(s). Sample white noise divides density by sqrt(dt); bias walk multiplies sqrt(dt). Additional gyro bias walk3deg/h/sqrt(h), accel bias walk0.05mg/sqrt(s) and speed-dependent vibration exist beyond the four advertised specifications. sim.py:212–215 adds base and vibration standard deviations, matching NoiseParams.from_spec at filters.py:61–71; fixed12m/s assumed vibration remains an approximation.
- sim.py:174–196 and filters.py:38–49: inverse discrete truth synthesis agrees with old-attitude specific force, second-order position, first-order velocity, right body rotation increment and optional left Earth rotation/Coriolis. Body-to-nav matrices, not quaternions, are used here. Default constant gravity[0,0,-9.81], no Earth rotation; optional fixed local model lacks geodetic transport. This shared simulator/filter mechanization is optimistic relative to independently generated field measurements.
- sim.py:218–262 and filters.py:243–249,411–415: GNSS antenna is p+Rlever with body-frame lever[0.5,0,1.2]m; filter uses same frame/sign.1Hz measurement indices are grid-aligned; actual elapsed period drives multipath GM evolution. Multipath starts at zero and continues during outages. Base white sigma_h1m is per-axis, sigma_v2m; multipath0.5m. GM states use stationary prior though simulator multipath starts0: an initialization approximation, not proven accuracy-dominant. GNSS-only budget scores antenna against antenna; online positions against IMU truth.
- filters.py:185–210,355–424: Phi=I+Fdt and Qd=GQcG.Tdt are first-order approximations, with exact auxiliary GM decay. Right-invariant gravity/bias couplings, additive body biases, SE23 exponential injection and finite reset are present. No new Jacobian sign or reset failure shown. Existing derivative/process discretization tests remain regression evidence, not a proof of real-world accuracy. filters.py:214–239 uses Joseph covariance update plus reset. Bias process noise expresses evolution uncertainty, not a new measurement or a way to restore missing forward-speed observability.
- pipeline.py:503–508 and filters.py:273–281,417–420: NHC zeroes lateral/vertical body velocity only. sim.py:169–173 deliberately includes small slip/heave. Default pseudo=nhc provides no forward-speed observation, no odometer and no ZUPT. pipeline.py:443–476 enforces optional externally verified stops/wheel constraints. A constant-speed pseudo-observation would assert vehicle dynamics that this accelerating scenario does not guarantee.
- pipeline.py:159–185,294–318 and filters.py:428–444: default initial mean is truth-perturbed with conservative navigation/bias priors mapped to native errors. Alternative causal sensor startup has explicit refusal; not evaluated as service availability in this trial. Truth initialization cannot support a deployment claim.
- pipeline.py:615–617 skips invalid GNSS while IMU and NHC continue;730–745 log same-epoch posterior. No smoothing is applied. An optional RTS would require transition/cross-covariance retention, and future-aided results must remain separate from online metrics. Final gap reaches the experiment end: a future endpoint observation cannot be silently inserted into online outage metrics.

## Pure-INS expectations and realistic targets

Flat unestimated one-axis turn-on accel bias bT²/2 is22.073/88.290m at30/60s. Gyro-bias gravity coupling gbT³/6 is6.421/51.365m. Base-white ARW gravity contribution is0.944/5.338m, VRW0.158/0.447m. These independent linearized component scales are neither a decomposition of the aided residual nor independent estimates of the observed error. Full vibration/RW endpoint priors and actual truth-initialized pure-INS measurements are in before/budget.json. Truth initialization resets navigation error, not the simulated sensor biases; thus it is diagnostic and unavailable operationally.

Asymptotic standalone GNSS radial H RMS sqrt(2*(1²+0.5²))=1.581m;V RMS sqrt(2²+0.5²)=2.062m. Multipath starts zero, and a finite realization may differ. GNSS-only cannot fill outages without an explicitly separate extrapolation model.

Planning ranges rather than acceptance guarantees: available H roughly0.7–1.5m after convergence,30s NHC-only gaps1–5m,60s5–15m on nominal drives, with larger tails. Available recovery transients and held-out excursions must stay visible. V roughly0.2–2m is plausible but not guaranteed. At20m/s a60s gap covers1.2km, a reasonable stress test for this IMU grade but no basis for a universal sub-metre online requirement. vmax20m/s is a cap; measured segment speeds/path lengths are in scenario_exposure. Seed90030s gap spans303.850m at mean10.128m/s; its60s gap spans537.138m at mean8.952m/s, so this seed is not actually a20m/s long-gap test. Separate explicit calibrated wheel aiding has stronger accuracy evidence in prior deliveries; it changes the sensor suite and is not a base-system target. No new field-tail bound or95% calibration claim.

## Frozen accuracy experiment

Prior along-track diagnostics and direction identify pre-gap accel/gyro bias error as a candidate limitation. Test filter accelerometer-bias density at factors1(native),0(constant-bias model),10(fast-bias model). Factor10 density means100 times spectral power. All three body axes are scaled; this is not claimed to isolate x alone. Same generated truth, IMU, GNSS and initialization are reused within each seed. No simulated bias is changed. No NHC sigma change, sensor addition, truth-fed update, learned model or gate change. Native independent baseline must match exactly. Entry bias errors, marginal sigmas and forward-speed errors diagnose convergence; covariance epochs are correlated and not an independent confidence experiment.

The zero-walk model knowingly under-models the simulator's real bias walk; the fast model intentionally over-models it. Both are sensitivity controls, not alleged bug fixes. Large-Q gains on one seed do not warrant promotion. Five seeds cannot establish a deployment tail bound; this frozen trial may close a simple explanation while leaving maneuver/tilt/bias identifiability unresolved.

## Decision and residual plan

Four fresh held-outs pooled60s H RMSE: native6.943222m,constant-bias6.922756m,fast-bias9.842320m. Fast-bias increases long-gap RMS on3/4 held-outs; its small seed900 gain11.057185→10.988918m is not robust. Zero-walk only changes held-out pooled long-gap RMS by-0.020467m and regresses seed900 to11.736130m; it knowingly removes real sensor evolution. Neither promoted. Available metrics remain approximately1m, so the frozen trial targets the observed long-gap problem rather than GNSS scoring hygiene.

Seed900 final gap holds98.350% of H SSE,93.577% along-track within that gap. Fresh998301 final gap holds only22.670%, so outage duration alone does not determine dominance. Current seed900 overall7.049255m and final-gap peak27.843559m are fresh measurements, separate from historical7.173m/28m. No base navigation change or achieved accuracy improvement is claimed. No new production bug has been demonstrated to fix.

Next bounded experiment: freeze an independent set of pre-gap motion regimes (straight constant-speed, longitudinal accelerations, left/right turns), preserve identical sensor realizations across regimes as far as causally meaningful, and report both changed scenario exposure and conditional accuracy; independently vary initial tilt and body-x bias. Measure posterior bias/tilt covariance coupling and forward-speed entry error before gaps, rather than fitting Q on one favorable seed. Compare each regime to its own native baseline; do not claim a gain on the original scenario from adding maneuvers. A sensitivity/Jacobian observability diagnostic should distinguish locally weak information from a coding error before introducing a vehicle-speed assumption. Optional wheel-slip/dropout validation belongs to its separate sensor configuration. Deployment startup service, joint covariance calibration, matched-speed independent field tails, HPL and DETECTION remain open. RTS remains optional offline-only and unimplemented in this round.

This round closes a frozen bias-dynamics accuracy hypothesis; the whole scheme remains MID_AUDIT. No external blocker is asserted. The concrete remaining limitation is insufficient evidence for a deployable base-system accuracy improvement and calibrated tail guarantee; five seeds and a negative density trial cannot resolve that. Independent review/regression status is recorded in delivery.json, not inferred from these measurements.

# Measured error budget and paired trial

All values below are measured, in metres. H/V denotes horizontal radial / vertical RMS. Baseline and native instrumented metrics match exactly on every seed, including heading, consistency and10s bins.

|Seed|Segment|Native H/V|Constant bias H/V|Fast bias H/V|
|---:|---|---|---|---|
|900|available|0.866504/0.803878|0.865657/0.803231|0.900672/0.837654|
|900|outage_60_90|1.612060/0.542102|1.625701/0.542924|1.139335/0.487033|
|900|outage_120_180|11.057185/0.597053|11.736130/0.609924|10.988918/0.610296|
|900|overall|7.049255/0.678215|7.475712/0.682604|6.989607/0.690826|
|900|available_30_60|0.950001/1.076772|0.949911/1.075648|0.948836/1.135249|
|900|available_90_120|0.772286/0.367099|0.770484/0.367695|0.848455/0.338951|
|900|terminal_available|1.252892/0.344534|1.254693/0.296879|1.219735/0.772447|
|998301|available|0.632805/0.240116|0.632018/0.232686|0.639047/0.442053|
|998301|outage_60_90|4.130722/0.524536|4.006309/0.511306|5.304206/0.410133|
|998301|outage_120_180|1.618208/0.038931|1.199198/0.047964|7.021093/0.144523|
|998301|overall|2.148808/0.280503|1.985636/0.273588|5.048945/0.346715|
|998301|available_30_60|0.730166/0.266916|0.730196/0.265858|0.718324/0.321284|
|998301|available_90_120|0.518140/0.210300|0.516166/0.194282|0.549077/0.536870|
|998301|terminal_available|0.427026/0.100474|0.427952/0.108952|0.441318/0.079229|
|998302|available|1.038029/0.426831|1.037676/0.424608|1.055008/0.546051|
|998302|outage_60_90|3.171686/0.199465|3.171659/0.198543|4.445342/0.336992|
|998302|outage_120_180|4.428359/0.632345|4.386225/0.661241|7.783374/0.494072|
|998302|overall|3.206389/0.490649|3.183103/0.504824|5.348968/0.489554|
|998302|available_30_60|0.650641/0.399931|0.650427/0.399987|0.664881/0.406738|
|998302|available_90_120|1.314923/0.452088|1.314418/0.448129|1.335044/0.655349|
|998302|terminal_available|1.368670/0.440915|1.383682/0.335836|1.271065/0.851965|
|998303|available|1.152935/0.836443|1.152542/0.833655|1.177011/0.888497|
|998303|outage_60_90|1.188792/0.249145|1.181671/0.242818|1.598794/0.749380|
|998303|outage_120_180|11.956521/1.975413|11.944725/1.944131|16.266577/3.244090|
|998303|overall|7.613143/1.361030|7.605492/1.341978|10.336135/2.152944|
|998303|available_30_60|1.253779/1.050790|1.254230/1.052287|1.241860/0.979125|
|998303|available_90_120|1.037394/0.544143|1.035949/0.532470|1.103562/0.789141|
|998303|terminal_available|2.107319/0.637536|2.110855/0.658751|2.139848/0.132474|
|998304|available|1.002668/0.231308|1.003490/0.230822|0.979658/0.320034|
|998304|outage_60_90|2.017857/0.205658|2.036723/0.208184|1.205138/0.169252|
|998304|outage_120_180|5.257946/0.113100|5.323973/0.107069|3.606506/0.367004|
|998304|overall|3.502482/0.187054|3.544378/0.185950|2.423601/0.317137|
|998304|available_30_60|1.177249/0.182809|1.177363/0.182767|1.171313/0.185014|
|998304|available_90_120|0.791887/0.271118|0.793833/0.270297|0.740195/0.412780|
|998304|terminal_available|0.557995/0.279523|0.543407/0.284819|0.915889/0.412842|

|Seed|Native 60s H SSE share|Native 60s along-track H SSE share|GNSS-only H/V|Pure INS30s H RMS/end|Pure INS60s H RMS/end|
|---:|---:|---:|---|---|---|
|900|98.350%|93.577%|1.427352/2.124529|9.458108/21.390072|42.694049/101.888813|
|998301|22.670%|99.949%|1.437553/1.862453|24.619557/55.836322|101.068327/230.906692|
|998302|76.247%|91.323%|1.569275/2.261422|16.454729/38.322520|75.687821/173.484157|
|998303|98.594%|97.402%|1.644640/2.391737|15.771322/35.926882|72.204827/161.668920|
|998304|90.085%|71.931%|1.557939/2.211827|10.477942/23.544439|34.179679/78.368949|

|Seed900 bin start(s)|H RMS|V RMS|
|---:|---:|---:|
|30|1.316197|1.373728|
|40|0.767821|1.132058|
|50|0.620955|0.556442|
|60|0.405447|0.532897|
|70|1.769030|0.552451|
|80|2.121875|0.540781|
|90|0.880121|0.362268|
|100|0.789884|0.416372|
|110|0.625097|0.315722|
|120|0.865706|0.389021|
|130|2.112952|0.435310|
|140|3.910160|0.559181|
|150|7.072573|0.711518|
|160|13.032748|0.744508|
|170|22.207902|0.651742|
|180|1.252892|0.344534|

|Seed|Variant|120s entry body-x accel-bias error / sigma(m/s²)|120s forward-speed error(m/s)|
|---:|---|---|---:|
|900|native|-0.005130/0.004290|-0.006415|
|900|constant_bias|-0.005165/0.003062|-0.005372|
|900|fast_bias|-0.009699/0.018387|-0.000219|
|998301|native|0.003590/0.004906|-0.077327|
|998301|constant_bias|0.004118/0.004042|-0.082551|
|998301|fast_bias|-0.002426/0.019506|-0.006559|
|998302|native|0.001855/0.006580|-0.065553|
|998302|constant_bias|0.001628/0.005502|-0.063670|
|998302|fast_bias|0.007133/0.026204|-0.107667|
|998303|native|0.008516/0.007274|0.063128|
|998303|constant_bias|0.008179/0.006564|0.060574|
|998303|fast_bias|0.020491/0.026346|0.108950|
|998304|native|-0.003027/0.007389|0.138727|
|998304|constant_bias|-0.003241/0.006983|0.139791|
|998304|fast_bias|0.004260/0.021173|0.118850|

## Held-out pooled horizontal RMS

|Variant|Available|30s|60s|Overall|
|---|---:|---:|---:|---:|
|native|0.976288|2.855146|6.943222|4.613178|
|constant_bias|0.976161|2.813117|6.922756|4.595678|
|fast_bias|0.983172|3.602227|9.842320|6.457802|

No variant is promoted. The matched simulator noise is not shown to be a dominant implementation bug. A bias-density knob cannot create missing forward-speed information. Bias error, tilt and maneuver coupling remain unresolved; entry marginals are not an additive causal attribution. This is an honest negative accuracy trial, not a scoring-only navigation claim. Full per-variant consistency and10s bins remain in bias_dynamics.json.

## Reproduction

Run `python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 998301 998302 998303 998304 --out <baseline-dir>` first, then `python -m scripts.audit_bias_dynamics --out <trial-dir>`. Use the project dependency environment and fixed seeds. Run `python -m pytest -q`; the new isolation test checks unchanged simulated samples and descriptor restoration even on exception. Raw long logs and full CSV evidence stay outside Git under the stage artifact directory.
