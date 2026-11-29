# Independent review: scheme_stream_sensor_payload

Verdict: **PASS for the bounded sensor-payload fix and paired evidence. Whole-scheme audit remains MID_AUDIT.**

Reviewed the uncommitted diff against parent `9ffbe07`, the initial FAIL review, `results/cc_scheme_audit/stream_sensor_payload/report.md`, simulator units and integration, filter GNSS update, and the fresh external before/after and streaming comparison evidence. Reviewer did not modify production code.

The initial FAIL findings are resolved. Base streaming accepts rank-deficient positive-semidefinite GNSS covariance when the innovation covariance is invertible; learned streaming preserves its positive-definite contract. Learned GNSS payload validation precedes duplicate/buffer checks and arrival bookkeeping. The common parser owns position and covariance storage and validates the symmetrized covariance used in the update. Base IMU samples are copied and checked for finite values before clock or queue mutation. No blocking new correctness issue was found in this diff.

Independent checks executed:

- `/tmp/ccgins-accuracy-venv/bin/python -m pytest -q tests/test_stream.py tests/test_stream_learning.py`: **40 passed in 159.30s**.
- Separate direct parser checks: ownership after caller mutation, rejection of indefinite/asymmetric covariance, base PSD acceptance, and learned PD requirement all PASS.
- Independently compared fresh `before/budget.json` and `after/budget.json`: equal. All three signed error CSVs for seeds 900, 140001, 140002 are byte-identical.
- Checked that the external `stream_parent.py` exactly equals `git show 9ffbe07:ccgins/stream.py`. Inspected `compare_stream.py`: compares every field of both stream states at every 10 Hz checkpoint. Fresh `stream_validation.json` contains all three seeds with exact parity; segment scores also equal inherited compact stream scores. Reviewer inspected these results rather than independently rerunning the full three-seed replay.
- Full regression output inspected: **478 passed in 295.56s**, run by implementing agent.

Evidence supports seed 900 available/30s/60s H RMSE of 0.886598/1.488475/11.016203 m and 98.462% H SSE in the long gap. Held-outs show the short gap can dominate. No valid-data accuracy improvement is claimed. IMU bias conversion at sim.py:208–209 is deg/h to rad/s and mg to m/s²; ARW/VRW conversion and the flat drift-prior terms agree with documented units. Report distinguishes historical 7.173 m from the measured current 7.019 m and marks provisional engineering targets as uncalibrated planning scales.

Scope limitations are appropriately explicit: initialization remains truth-perturbed; joint colored-GNSS/process/NHC covariance and independent tails/physical replay remain open. RTS is absent and any future smoother must be separately scored. This review does not certify all historical scheme code or close DETECTION; confirmed_v08 remains false. Early inherited test attempts with missing runtimes failed collection and were superseded by the successful correct-interpreter run above. An interrupted duplicate parity log is not evidence of a failed estimator test; the completed stream result was inspected separately.
