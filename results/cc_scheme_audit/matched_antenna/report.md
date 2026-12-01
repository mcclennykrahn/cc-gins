# Matched antenna-point audit (closed, diagnostic only)

Status: CLOSED as a diagnostic. No production estimator change, no accuracy promotion.
DETECTION=FAIL, confirmed_v08=false.

Question: is the reported IMU-origin H error materially different from the error at the
GNSS antenna point that the filter actually observes (p + R·lever)? If it were, part of the
available-segment error would be a lever-arm/reference-point artifact rather than navigation error.

Method (`scripts/audit_matched_antenna.py`): unchanged `configs/example_sim.yaml`, seeds
900/180001/180002. On the same valid 1 Hz fix epochs after t_start=30 s, compare (a) online
posterior antenna point `p_est + R_est·lever` against true antenna, (b) online IMU-origin error,
(c) raw GNSS fix minus true antenna. Epoch/time/truth alignment is asserted in the script.
The run was reproduced byte-identically from the interrupted round's evidence
(`budget.json` == the inherited `antenna_1796062808005782864/budget.json`).

| Seed | Segment | n | Online antenna H / V m | Online IMU-origin H / V m | Raw GNSS H / V m |
|---|---|---:|---:|---:|---:|
| 900 | available | 61 | 0.874 / 0.897 | 0.876 / 0.897 | 1.427 / 2.125 |
| 900 | available_30_60 | 30 | 0.949 / 1.186 | 0.953 / 1.186 | 1.385 / 2.208 |
| 900 | available_90_120 | 30 | 0.768 / 0.474 | 0.768 / 0.474 | 1.484 / 2.072 |
| 180001 | available | 61 | 1.139 / 0.159 | 1.137 / 0.159 | 1.623 / 1.916 |
| 180002 | available | 61 | 0.839 / 0.344 | 0.837 / 0.344 | 1.470 / 2.478 |

(The available row includes the single terminal 180 s fix; per-segment rows incl. terminal are in budget.json.)

Finding: antenna-point and IMU-origin errors agree within 0.004 m H on every segment and seed,
so the reference-point choice is not an error source worth pursuing. The online filter is
0.4–0.6 m H (and 1.2–2.1 m V) better than raw single fixes on the same epochs. The residual
available-segment error (~0.8–1.1 m H) is dominated by correlated GNSS error (0.5 m, 30 s GM
multipath that the filter models as white), not by lever-arm handling. Audit closed.
