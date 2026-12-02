# Independent bounded review — PASS

Scope: code diff adding body-x-only accelerometer-bias density experiment and its regression tests. Independent reviewer inspected current code and generated evidence. This is not whole-scheme acceptance, an accuracy promotion, or integrity acceptance.

## Findings

No blocking correctness issue found. InEKF._jacobians in ccgins/filters.py maps G[12:15,9:12]=I: G[:,9] is exactly the additive body-x accelerometer-bias driving-noise column. Scaling it by factor k changes only that contribution to Q by k²; F, nominal mechanization, the data-generating IMU model, and other-axis densities remain intact. Native factor1 is a no-op. Patching this Jacobian leaves NavFilter.propagate's colored-GNSS augmentation and exact Gauss-Markov block untouched. unittest.mock.patch restores the class method after exceptions.

Independent targeted regression: 8 passed in 1.52s. The new propagation test exercises the 18-state colored-GNSS filter and checks the entire covariance difference against a sole body-x bias diagonal increment plus unchanged nominal state. Existing test checks unchanged synthetic IMU data for the older all-axis intervention. New intervention accesses only filter Jacobians after sensor generation; it cannot alter truth or synthetic IMU values.

Independent JSON cross-check: trial has exactly nine rows for seeds900/1002301/1002302 and variants native/constant_bias/fast_bias; every native row's segment summary exactly equals the separately generated before/budget.json row. Sensor inputs are built once per seed and reused for all variants; seeds use the same native example config and t_start30. Truth is used for reported diagnostics, not an added navigation update.

Both altered densities fail the frozen promotion criterion. Body-x constant-bias reduces seed900 long-gap H RMSE11.057185→10.888304m, but worsens both fresh held-outs2.432718→2.454986m and4.198463→4.231272m. Fast density worsens seed900 and held-out1002301, despite improving1002302. Closing both as unpromoted is supported; promoting either from these results would fail review.

## Limits

Only three trajectories and one motion family; no broad calibration or service-availability claim. The filter intervention changes bias dynamics for the entire trajectory, including the gap, so this experiment alone cannot identify whether pre-gap convergence versus during-gap dynamics causes an effect. No production navigation change is justified by these results. NIS/NEES and full system acceptance remain outside this bounded review. DETECTION must remain FAIL; confirmed_v08 false. Full regression remains the parent agent's separate required check.

Minor nonblocking documentation issue noted to author: module introduction says all axes although --forward-only now exists; update that wording before finalization.

## Reviewed sources

- `scripts/audit_bias_dynamics.py` SHA256 `6e3776660912b029ed2e8bf171264e468c799e0c05d086c3c8dc5799fa9b906a`
- `tests/test_audit_bias_dynamics.py` SHA256 `13648c8f05fb7660feedef760e0b17f86efbf2d92ba93c95cc2ec42ef2f49c0a`

## Final evidence review — PASS

Independently loaded before/budget.json and after/budget.json: full JSON objects exactly equal for all three trajectories. All trial native segment summaries exactly equal baseline. Independently checked all nine reported experimental H/V segment rows, three native H/V/SSE rows, GNSS/pure-INS tables and seed900 ten-second bins against JSON; displayed rounding agrees. Report now explicitly states full-trajectory intervention cannot distinguish pre-gap convergence from during-gap process dynamics and correctly defines antenna scoring. Module docstring corrected. No blocking issue found in final bounded report. Full regression log independently inspected: 776 passed in 118.88s. Final script SHA256 `6e3776660912b029ed2e8bf171264e468c799e0c05d086c3c8dc5799fa9b906a`; test SHA256 `13648c8f05fb7660feedef760e0b17f86efbf2d92ba93c95cc2ec42ef2f49c0a`.
