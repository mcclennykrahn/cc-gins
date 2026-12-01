# Review — wheel_config (separate configuration)

Reviewer: Grok Bot, direct development (self-review pass over diff and evidence; no second
agent was available).

Checks:
- Diff: `ccgins/wheel.py` (new), `ccgins/filters.py` (generic auxiliary states; colored-GNSS
  block now at `cg_index`), `ccgins/zupt.py` (scale-aware wheel update), `ccgins/pipeline.py`
  (config flags), `ccgins/stream.py` (explicit rejection), `ccgins/cli.py` (`wheel:` section).
- Base path untouched: full suite passes incl. historical regressions; held-out colored-GNSS
  per-seed JSON re-generated after the auxiliary-state refactor is identical to the previous
  stage's output.
- Truth isolation: `true_scale` is set on the data object for diagnostics; grep shows the
  filter/pipeline never read it. Slip is deliberately unmodelled in the filter.
- Jacobian: `∂[(1+s)h(x)]/∂x = (1+s)H`, `∂/∂s = h`; unit test drives scale estimate to 2%.
- Labelling: config file header, CLI `extra_sensors`, report title and protocol all say
  SEPARATE CONFIGURATION; report keeps base numbers next to wheel numbers and lists limits.
- Held-out run once after freezing; nothing tuned on seed 900; the no-scale negative control
  and the 30 s gap regression of the colored variant (2.156→2.517 vs scale-only) are reported.
- Full suite: 685 passed, 2 skipped; `git diff --check` clean.
Outcome: PASS. DETECTION=FAIL, confirmed_v08=false.
