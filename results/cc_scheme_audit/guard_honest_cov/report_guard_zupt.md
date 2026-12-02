# Why 997121's along-track error keeps growing after 431 s, and a cluster-confirmed guard ZUPT

Not for main, not a DETECTION v4, confirmed_v08 untouched (false). Own self-review.
Protocol `protocol_guard_zupt.json` was committed (`7a6d8e7`) before this evaluation. Seeds: already-used 997101-997124 and 998520 only.

## Diagnosis (base frozen DETECTION config, development seeds)

Frozen `cfg.zupt` is False, so neither A nor B receives a zero-velocity update. Turning the existing `zupt=True` on (default `zupt_require_gnss_stop=True`) is a **no-op** on these 1 m GNSS scenarios: the two-epoch test `(|Δp|+uncertainty)/gap < 0.25 m/s` with `gap ≤ 2 s` cannot fire, because the GNSS uncertainty alone is several metres per second. A bit-identical rerun of 997121 and 998520 confirmed zero accepted ZUPTs.

### The 10.6 s stop (408.2-418.7 s) on a ~2° downhill
The vehicle is at rest on a designed road-grade sinusoid (true pitch ≈ −2.0° to −1.5°, specific force f_x ≈ −0.33 m/s²). Lateral/vertical NHC runs at 10 Hz and is healthy (NIS mean 0.03, all accepted) but does **not** observe along-track velocity. B's along-track error grows −0.082 m/s over this stop, and the integral of `-g·δθ + δba` matches it to 1% (mean pitch error +0.074°, residual accel bias 3.7 mg). This segment is fully explained.

The scheduled reseed at 420 s then copies A (also never ZUPT'd: dv_along = −0.145 m/s, vel NEES 6.25, pitch error +0.06°) into B, undoing whatever B had accumulated and inheriting A's offset. Acceleration starts at 419 s.

### After 431 s: not straight, not level
Speed is constant at 17.96 m/s, but this is not a straight level cruise:
- downhill grade, height 13.4 → 5.5 m by 455 s, true pitch −1.35° drifting toward 0°;
- a **gentle turn**: 20° of yaw in 12 s, peak yaw rate 2.9 °/s, lateral accel 0.91 m/s².

Pitch/ba leak explains only about half of the −0.41 m/s growth from 431 to 443 s (best integral ≈ −0.12 to −0.23 m/s). The rest is a sharp jump at 433-435 s, also visible on A (A vel NEES 19.6 at 434 s). A then recovers via GNSS by 443 s (dv ≈ 0); B cannot, and the residual stays around −0.6 to −0.76 m/s until the 455 s deceleration. NHC remains quiet (NIS mean 0.16), so it does not pull the along-track error back.

### Why 998520 collapses after 404 s (contrast)
That window is a **hard turn**, not a cruise: 65° of yaw in 7 s, 9.9 °/s, 2.54 m/s² lateral. NHC is strongly excited (NIS mean 0.35, lateral residual RMS 0.057 m/s). Earlier ablation already showed that turning NHC off on B moves the 998520 alarm earlier (408 s). The collapse is NHC coupling during a sharp turn, not "NHC working in cruise."

### Re-arming CUSUM when leaving the stop
Would not help 997121: CUSUM is already 0 at 419-420 s; it starts climbing during/after the acceleration.

## Registered change (evaluated below)
Opt-in, defaults off and bit-identical: `guard_zupt` with a GNSS **cluster** confirmation that can actually fire at 1 m GNSS (window 6 s, horizontal RMS ≤ 3 m, ≥ 4 fixes) plus the existing IMU zero-velocity detector, stepped at the IMU rate. ZUPT is applied to the **guard only** (A is unchanged). Reseed from A is skipped for 30 s after the last accepted guard ZUPT, otherwise the 420 s copy would overwrite a ZUPT-aligned B. A priori values (from the diagnosis and GNSS noise, not from alarms): window 6 s, RMS 3 m, hold 30 s.

## Evaluation

Registered parameters were not retuned after seeing the numbers.

| variant | FA holdout 12 | FA all 25 | 0.2 m/s (24 seeds) | 0.5 | 1.0 |
|---|---|---|---|---|---|
| base | 1 (998520) | 2 (997121@447, 998520@461) | 0 miss, 0 pre, 53 (118) | 0 pre, 16 (74) | 0 pre, 8 (13) |
| guard_zupt_cluster | 1 (997115@260) | **3** (997105@250, 997115@260, 997121@468) | 0 miss, **2 pre** (997105, 997115), 59 (107) | 2 pre, 17 (74) | 2 pre, 9 (19) |

998520's clean false alarm is gone. 997121 is only delayed 447→468 s (ZUPT did fire on the 408-419 s stop: 411.0-418.6 s). Two **new** clean false alarms appear on seeds with long stops (997105: 37 s stop at 258-295; 997115: 40 s stop at 220-260), and those same times show up as pre-attack alarms. The 30 s reseed hold, which is needed to protect the 420 s copy after a short stop, leaves B without a copy from A for 30 s of subsequent motion after a long stop, and CUSUM walks on that stale guard.

**Do not adopt this candidate.** The diagnosis of the 431-443 s growth still stands; stop-ZUPT on B is physically right for the stop itself, but it does not remove the post-accel turn/grade transient, and the reseed-hold side effect is harmful on long stops. A later design, if any, would need a tighter hold (just long enough to skip the immediate post-stop reseed) registered up front — not tuned on these numbers. confirmed_v08 stays false; v4 not run.
