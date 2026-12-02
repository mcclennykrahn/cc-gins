# Experimental guard options (opt-in, not on main, not a DETECTION v4)

Diagnosis (see `/workspace/cc-gins-v4-notes/README.md`, 2026-12-02 NHC / 390 s sections):
the two clean false alarms start from a guard reseed that can copy a mildly
overconfident main filter, then along-track velocity error grows after
longitudinal acceleration (gravity leak from a ~0.1 deg pitch error, plus a
part the simple model does not close). NHC on the guard does not cause the
peak; turning it off makes 998520 alarm earlier (408 s vs 461 s).

Two opt-in Config flags, default off, bit-identical to the previous default
(tested). A priori values, chosen before the informal eval: pitch-leak Q of
0.1 deg, and a 10 s CUSUM hold after |along-track accel| of the guard exceeds
0.5 m/s².

Clean informal eval, already-used seeds 997101-997124 and 998520 (25 runs):

- base: 2/25 false alarms (997121 at 447 s, 998520 at 461 s)
- leak 0.1 deg: still 2/25 (449 s, 466 s) — too weak
- hold 10 s: 0/25 false alarms, but the hold is active for ~37-47% of the run
- leak+hold: 0/25, same story as hold

Informal attacks on 997101-997124 (stage-2 ramps from 300 s). Base: 0 pre-attack
alarms, 0 misses, median delays 53 / 16 / 8 s at 0.2 / 0.5 / 1.0 m/s.
Hold 10 s: 10/24, 4/24 and 2/24 misses at those rates; median delays 130 / 75.5 /
68.5 s. Unique seeds with at least one miss: 997101, 997104, 997106, 997108,
997111, 997114, 997118, 997119, 997120, 997123.

**Do not adopt the accel hold as a DETECTION candidate, and do not merge this
branch to main for a v4 claim.** The 0.1 deg leak Q is physically motivated but
not strong enough. confirmed_v08 is unchanged. Seeds 998501-530 and 998701+
were not used. Full suite: 723 passed.
