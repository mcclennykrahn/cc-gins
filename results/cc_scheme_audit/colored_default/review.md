# Review: colored_default (self-review + re-review, Grok Bot direct development)

No independent AI reviewer reviewed this stage; both passes are my own.

## Self-review
- **Full suite after the flip.** One failure: the along-track replay built a 15-state
  filter from an 18-state covariance.
  - Fixed with the core marginal, justified analytically in report.md.
  - The replay-equals-production test passes.
- **Scripts that slice or replay covariance under the reference config.** These were found
  by grep. Rather than patching each one, every script that hard-codes the reference config
  now defaults to the frozen legacy file, so committed evidence stays reproducible.
- **Default-change mechanism.** The legacy file body is byte-identical to the pre-change
  reference config (diff checked).
- **Wiring check.** A CLI run of the new config gives seed 900 overall 7.049 m, which equals
  the 'colored' variant in dev.json.
## Re-review
- **Old and new baselines.** Both are recorded side by side. The slightly worse result on
  seed 900 is stated, not hidden.
- **Scope of the default.** The library default `Config.gnss_colored` stays False. This is
  deliberate: stream mode requires explicit colored parameters and real-data scenarios have
  no multipath model. It is documented in the report.
- **Historical docs.** The historical docs/*.md audits still quote example_sim.yaml
  commands. They describe the pre-change state; the README points to the legacy file.
## Outcome
PASS (full suite in pytest.txt).
