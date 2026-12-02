# Independent review: PASS (bounded candidate)

Reviewed independently on 2026-12-02 by the separately staffed review agent. Scope: exact dirty candidate `ccgins/pipeline.py`, `tests/test_startup.py`, `scripts/audit_maneuver_transfer.py`, and `tests/test_audit_maneuver_transfer.py`; report, confirmation protocol, before/after budgets and maneuver evidence. All four file hashes match `candidate_sha256.txt`.

No blocking code or evidence defect found. At pipeline.py:426 the TCN's first live epoch is startup index plus WINDOW. The loop appends attitude at sample k before propagating sample k, then inference at kk=k+1 consumes raw samples [kk-WINDOW:kk]. Thus both histories contain exactly the corresponding post-start samples once the new gate opens. Existing warm-start and legacy CNN timing is retained. Independent guard attitude and bias remain separate. The regression executes real TCN shape validation and checks every raw window for both filters at non-dividing cadence.

The maneuver transformation composes the existing flat-ENU yaw/speed interventions by translating only the time coordinates during pulse generation, restores native epochs, and retains changed state across both interventions. Full-route mechanization and gap velocity/rotation identity tests passed. Positions legitimately differ after the intervention; these are changed-scenario results and cannot establish default-scenario accuracy improvement. The report states this limit and closes the failed held-out hypothesis unpromoted.

Validation executed in this review:

- `OMP_NUM_THREADS=1 MKL_NUM_THREADS=1 /workspace/venvs/ccgins/bin/python -m pytest -q tests/test_startup.py tests/test_audit_maneuver_transfer.py`: **17 passed in 9.50s**.
- Executed `reviews/verify_budget.py`: PASS reconstructing segment H/V RMSE, maxima and counts independently from signed-error CSVs; before/after budgets and three full error traces are identical; all maneuver time-bin SSE/count sums agree with segment budgets.
- Confirmed inherited early/both improvement on 900/999901/999902 and failure of both criteria on frozen confirmation seed 1001201. Native seed-900 H available/30s/60s/overall = 0.866504/1.612060/11.057185/7.049255 m, matching report rounding.
- `sha256sum -c reviews/candidate_sha256.txt`: all four PASS.

The earlier recorded full-suite result is 772 passed in 128.34s; this reviewer independently reran the focused suite, not the full suite. Parent is running fresh regression. This PASS authorizes only the bounded fix/experiment candidate subject to that regression. Whole-scheme acceptance remains incomplete; DETECTION FAIL, confirmed_v08=false, no accuracy or V0.8 promotion.
