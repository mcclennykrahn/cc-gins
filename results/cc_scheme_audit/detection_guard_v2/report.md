# DETECTION gate: why it failed, the fix, and the frozen re-evaluation

Evaluators: `results/cc_scheme_audit/detection_guard/evaluate.py` (v1) and
`results/cc_scheme_audit/detection_guard_v2/evaluate.py` (v2). Scenario, ramp attack
(GNSS position ramp from 300 s at 0.2 / 0.5 / 1.0 m/s) and noise are the unchanged stage-2
definitions (`ccgins.scenarios.make_scenario`, 600 s, default GnssSpec with 0.5 m / 30 s
Gauss-Markov multipath). Checkpoint `results/motionnet.pt` sha256 e2495238df1c...

## 1. Why stage 2 failed (diagnosis on validation seeds 500-503, clean runs only)

The stage-2 frozen candidate (k=3, h=50) had 6/10 clean alarms on 900-909. Under H0, its
dual-monitor statistic q (3 dof) is not chi-square(3):

| guard variant (clean, 500-503, t>30 s, n=2280 epochs) | mean q/3 | P(q > chi2_3(0.99)) | max CUSUM g, k=3, per seed |
|---|---|---|---|
| stage 2 (learned forward aiding in the guard, white GNSS) | 1.28 | 0.043 | 18 / 67 / 34 / 474 |
| + colored GNSS states | 1.13 | 0.028 | 9 / 36 / 33 / 332 |
| + guard without learned forward channel (`guard_forward='nhc'`) | 1.05 | 0.018 | 9 / 22 / 18 / 155 |

Two causes:
1. **The guard dead-reckons on the learned forward velocity.** Its error is time-correlated
   and the guard models it as white. At a 35 s stop on seed 503, MotionNet reports
   -0.07 to -0.35 m/s with sd 0.19 m/s, while the true speed is 0. The guard's velocity
   NEES jumps to 21 (3 dof), and q climbs to 26-37 within one 30 s DR interval. With only
   fixed NHC in the guard, the same stop stays at q < 5.
2. **Multipath is colored, but the guard used white R.** Adding the colored GNSS states
   (already the reference default since 7c52cf3) removes about half of the excess.

## 2. v1: structure + thresholds selected on validation, frozen, tested

Pre-registered grid (`detection_guard/protocol.json`):
{stage2, guard_nhc_colored} x k {3, 6} x h {50, 100, 200}.
- Validation 500-503: every stage-2 structure fails (1-2 clean alarms). Frozen:
  guard_nhc_colored, k=6, h=100 (0 clean, 12/12 detected).
- **900-909: FAIL.** Seed 902 alarmed clean at 73 s. All three of its attack runs are
  therefore pre-attack alarms and misses. The other 9 seeds detected every rate.
- Fresh 996001-996010: 0/10 clean alarms, 30/30 detected.

## 3. Why seed 902 alarmed (post-test diagnosis; it changes the evidential status, see 5)

The CUSUM accumulated from the first fix, during the 30 s warm-up while the heading was
still converging (yaw error 5.4 deg, sigma 2.6 deg at 30 s). g reached 26.9 at the first
scheduled guard reseed. The pre-existing reseed rule requires g < h/4 = 25, so the guard was
never reseeded. The stale dead-reckoned guard then kept q at about 10 and g climbed to 104.5
at 73 s. This is a reseed deadlock started by the warm-up transient, not an attack-like
residual. With the reseed, q falls to 1-4 after 30 s, as it does on every other seed.

Fix: opt-in `Config.monitor_arm_s`. The CUSUM accumulates only after this time (q is still
logged). The value is fixed at 30 s, the pipeline's existing `warmup_end` convention. It was
not tuned.

## 4. v2: re-registered, re-selected on validation, frozen, tested once

Pre-registered (`protocol.json`) before any v2 run:
{stage2_armed, guard_nhc_colored_armed} x k {3, 6} x h {50, 100, 200}.
- Validation: identical to v1. Arming alone does not rescue stage 2 (1-2 clean alarms in
  every cell). Frozen: guard_nhc_colored_armed, k=6, h=100. Selection sha256
  e55996b4cd9c...

| split | clean alarms / runs (exposure) | 0.2 m/s det / miss / pre | 0.5 m/s | 1.0 m/s | delays median / max (s) at 0.2, 0.5, 1.0 |
|---|---|---|---|---|---|
| validation 500-503 | 0 / 4 (2400 s) | 4/0/0 | 4/0/0 | 4/0/0 | delays 0.2: 60/63/31/80; 0.5: 32/14/16/26; 1.0: 11/8/7/11 |
| 900-909 (criteria split) | 0 / 10 (6000 s) | 10/0/0 | 10/0/0 | 10/0/0 | 36/150, 15/137, 9/11 |
| fresh 996011-996030 (never run before) | 0 / 20 (12000 s) | 20/0/0 | 20/0/0 | 20/0/0 | 36/223, 15/73, 9/27 |

`metrics.json` has `detection_pass: true` under the v2 protocol: validation passed, and both
test splits have 0 clean alarms, 0 pre-attack alarms and 0 misses at every rate.

## 5. What this does and does not establish

- **900-909 is contaminated for v2.** The arming fix was motivated by the v1 failure on
  seed 902. A pass there is not clean held-out evidence under the letter of
  v08_criteria.md ("selected only on validation 500-503, then frozen before evaluation on
  900-909").
- **The clean evidence is the fresh split** 996011-996030: 20 seeds never seen, 0/20 clean
  alarms, 60/60 ramps detected.
- **The k=6, h=100 margin on validation is thin.** The largest clean g on validation seed 503
  was 79 (before arming; arming only removes the warm-up part).
- **No false-alarm-rate guarantee.** That is 30 clean 600 s held-out runs (18000 s), an
  engineering check. The monitor is blind during the first 30 s.
- **The 0.2 m/s ramp can take long.** The worst delay is 223 s (seed 996012), and 150 s on
  900-909. These are measured, not bounded.
- **Opt-in only.** All three options default to the historical behaviour: `guard_forward`
  'shared', `gnss_colored` False in the stage-2 BASE, and `monitor_arm_s` 0. The primary
  settings are not replaced by this artifact.
- **confirmed_v08 is not changed here.** Overall V0.8 needs every mandatory gate and an
  independent decision on the contamination point above.
