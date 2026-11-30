# Independent code review — FAIL (initial review)

Reviewed current diff against e017cee, limited to production scoring/history-covariance validation and regressions. No repository files changed by reviewer.

Finding: ccgins/metrics.py:53 permits asymmetry with rtol=1e-10, atol=1e-12, but :56 Cholesky validates only the lower triangle; :70–71 invert the original full matrix. A near-singular covariance with tolerated asymmetry therefore bypasses positive-definiteness validation and still produces negative NEES and false 100% coverage, defeating the intended fix.

Independent reproduction (two equal epochs, error [1,-1,0]):

```python
P = [[1, 1+5e-11, 0], [1, 1+1e-11, 0], [0,0,1]]
```

Symmetry check passes; Cholesky succeeds; symmetric-part minimum eigenvalue is approximately -2.00000017e-11. summarize returns anees_pos=-33333330575.821194 and coverage95_h=1.0.

Required correction: after rejecting material asymmetry, validate and score one identical symmetric covariance (e.g. averaged symmetric matrix), or use a stricter symmetry policy; add a regression for this case. Re-review required before commit/push. General overflow safeguards remain outside this bounded change and must not be claimed as handled.

Other reviewed behavior: scalar epochs short-circuit safely before len(t); nonfinite histories, dimensional mismatches, out-of-order/duplicate epochs, singular/negative covariance and invalid pre-start histories are intentionally rejected. Existing outage iterator semantics are retained. Focused test result pending at review write time.

Independent focused regression: 96 passed in 2.31s. Existing tests did not exercise the tolerated-asymmetry bypass above.
