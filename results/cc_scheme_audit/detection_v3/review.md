# Self-review + re-review: detection_v3

## Self-review
- **Pre-registration:** a1c97d2 was pushed before the run (`git ls-remote` showed a1c97d2, then
  8d286d1).
  - Seeds 998501-998530 were checked unused across ccgins-direct, cc-gins and ccgins-v08 before
    being recorded.
- **Frozen config:** asserted at run time equal to v2's frozen candidate. The checkpoint sha256
  matches the v2 freeze.
- **Harness fix (8d286d1):** a process-pool pickling crash that happened before any work completed.
  No metrics existed and no result was seen. The criteria and config are untouched. Disclosed.
- **Clean code during the run:** an unrelated uncommitted diagnostic in pipeline.py was stashed for
  the run, so the run used exactly the committed code.
- **One shot:** metrics.json is written once and the evaluator refuses to overwrite it.
- **Full suite:** see pytest.txt.

## Re-review
- The FAIL is reported as FAIL. There is no post-hoc reinterpretation, and the descriptive note is
  labelled as such.
- confirmed_v08 is untouched (false). The decision is the owner's.

Outcome: the stage is executed and reviewed; the DETECTION gate is FAIL.
