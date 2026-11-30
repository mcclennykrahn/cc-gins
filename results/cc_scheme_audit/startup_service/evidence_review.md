# Independent evidence review — startup service availability

Verdict: PASS for bounded MID_AUDIT delivery. Whole-scheme operational validation remains incomplete; DETECTION FAIL and confirmed_v08=false are preserved.

Reviewed report.md, summary.json, validation.json, before/after budget.json and error CSVs, navigation/navigation.json and causal NPZ traces, source citations and full regression log under /workspace/ccgins-v08/results/cc_scheme_audit/startup_service_1796026902035906509/.

Independent checks:

- Before/after budget JSON content equals exactly on900/169001/169002. Signed CSV bytes equal exactly, and independently recomputed SHA256s match validation.json. No production accuracy improvement is claimed.
- Recomputed summaries from navigation rows. Held-out summary uses exactly169001–169008, excluding known anchor900. Four available/four unavailable and all-screen service passes4/8 are correct. Every segment's conditional4/4 and unconditional4/8 counts, thresholds and paired delta ranges/medians match summary.json and report rounding. Pooled navigation summary is also consistent and explicitly distinguished.
- Independently recomputed H/V RMSE and H maximum for all three screened segments from every available causal trace. Results match navigation.json. Scored times match the full original10Hz grid30–180s within floating-point grid representation tolerance3e-14s, validating common epoch support in this caller. Batch/stream maximum position deltas are all exactly zero.
- Reported baseline budget, GNSS-only and pure-INS quantities agree with saved numerical evidence. Source citations identify actual unit conversion, frames/integration, lever, Jacobian/injection/reset, initialization, constraints, outage and logging implementation. No fabricated new navigation bug or unsupported structural fix is asserted.
- Physical scales distinguish unaided exact-entry diagnostic from online aided accuracy. Experimental startup assumptions and uncalibrated diagonal prior are prominent; frozen development screens are not relabeled acceptance gates. Small eight-drive split is not presented as a reliable refusal/tail probability estimate.
- Full regression log:562 passed in81.78s. Targeted independent code-review regression separately passed9 tests.
- Repo docs/scheme_startup_service_audit.md and compact results/cc_scheme_audit/startup_service/{summary,validation}.json match their external evidence counterparts byte-for-byte.

No material findings requiring correction. Operational startup protocol/joint covariance calibration, independent matched-speed/maneuver field outage tails, and DETECTION remain open. This PASS approves evidence and instrumentation only, not V0.8 readiness.
