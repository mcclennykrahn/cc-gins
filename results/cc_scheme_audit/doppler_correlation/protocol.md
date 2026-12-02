# Frozen receiver correlation sensitivity

Parent beb8fcd. Whole-scheme MID_AUDIT; DETECTION FAIL, confirmed_v08=false.

Baseline first: `python -m scripts.audit_scheme --config configs/example_sim.yaml --seeds 900 999401 999402 --out <evidence>/before`.
Trial: `python -m scripts.audit_doppler_correlation --seeds 900 999401 999402 --out <evidence>/trial`.
External evidence: `/workspace/ccgins-v08/results/cc_scheme_audit/doppler_correlation_1796226884791926992/`.

Same original sensor inputs and warm start for every arm. Added synthetic receiver velocity at valid position epochs only. White 0.1m/s vs white+stationary GM 0.1m/s,tau30s; latter uses naive R=.01I and marginal R=.02I. Sensor GM evolves through outages and uses independent RNG. No parameter selection after results. Frozen criterion: improve long-gap H RMSE on both new held-outs versus native. No production/default promotion based on synthetic sensors; real errors/availability remain unvalidated.

This is an accuracy sensitivity experiment, not a scoring-only change. No claim to jointly calibrated uncertainty from white covariance inflation. Existing Doppler lever-rate approximation remains declared. Signed error/covariance traces, full per-segment H/V and10s time-bin metrics retained externally.
