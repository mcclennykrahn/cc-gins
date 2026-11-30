# Independent re-review — FAIL pending evidence correction

The covariance correction resolves the initial review finding: ccgins/metrics.py now symmetrizes tolerated roundoff at line57 before both Cholesky validation and subsequent scoring. The reproduced indefinite symmetric part raises ValueError. Added regression covers that bypass and valid roundoff averaging. Focused tests:98 passed in2.02s.

Independent raw-trace recomputation passed for all7 segment dictionaries on900/178001/178002, including H/V RMS, counts, maxima, endpoints and SSE fractions. See results/cc_scheme_audit/production_covariance_1796049040462678829/independent_trace_check.json in the v08 folder. Before/after budgets compare equal and recorded raw-trace hashes match.

Remaining evidence failure: running final verifier with PYTHONPATH=. OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 python results/cc_scheme_audit/production_covariance/verify.py --evidence <candidate> fails at line31 `assert before == after`. Symmetric averaging can change NEES roundoff, so pre-fix verification.json exact-production-equality assertion is stale. Require explicit tolerance-based comparison for consistency values, retain exact navigation/raw-budget comparison, regenerate verification.json and update any report assertion before PASS. No further production-code issue found within this bounded scope.
