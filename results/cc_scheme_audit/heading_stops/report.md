# Heading hold through stops and course check after a stop: measured; nothing implemented

Question: for long-stop-before-outage cases (worst seed 993038), would (a) an explicit heading
hold through stops or (b) a GNSS course check once moving reduce the heading error at the next
outage? `scripts/audit_heading_stops.py` covers 29 true stops of >= 5 s across the 16 dev
seeds plus 993001-040. It reports the yaw error and 1-sigma at stop start, at stop end, and
10 s after motion resumes. Evidence: `dev_993.json` (`example_sim_wheel_stop.yaml`) and
`dev_993_wheel_no_stop_updates.json` (`example_sim_wheel.yaml`, no ZUPT/ZARU).

| 24 mid-run stops (mean 27.8 s) | without ZUPT/ZARU | with ZUPT + yaw ZARU (wheel_stop) |
|---|---|---|
| yaw change across stop, RMS / max | 0.197 / 0.534 deg | 0.109 / 0.253 deg |
| yaw sigma at start -> end (mean) | 0.270 -> 0.327 deg (grows) | 0.152 -> 0.123 deg (does not grow) |
| yaw z at stop end, RMS | 0.87 | 1.00 |

| 5 startup stops (from t = 0, mean 47.6 s) | without | with |
|---|---|---|
| yaw sigma start -> end | 5.00 -> 4.95 deg | 5.00 -> 4.87 deg |
| yaw z at stop end / 10 s after moving | 0.79 / 0.54 | 0.81 / 0.62 |

## Decision
* **(a) Heading hold: not needed.** Yaw-axis ZARU is already the differential form of a
  heading hold. With it, heading neither drifts nor inflates across stops.
  * The yaw change across a stop is about 0.1 deg RMS, and most of it is GNSS-driven
    correction, not drift.
  * The ARW limit for a 28 s stop is 0.3 deg/sqrt(h) x sqrt(28/3600 h) = 0.026 deg.
  * An extra integral hold (a stochastic clone of yaw at stop entry) would have less than
    0.1 deg of headroom, which is below 0.05 m of cross-track over a 60 s outage at 10 m/s.
* **(b) Course check: no information gain, so not implemented.** A GNSS course is a function
  of the same position fixes the filter already assimilates. Feeding it as a measurement
  would count those fixes twice and make the filter overconfident. The filter's yaw stays
  consistent after motion resumes (z RMS 0.6-0.9), so the check would also have nothing to
  catch in simulation.
* **993038 stays information-limited.**
  * Heading is unobservable for its first 54 s at rest, so the warm-start error persists:
    4.3 deg at t = 0, 3.4 deg at 53.8 s, sigma 4.86 deg.
  * 10 s after moving it is 1.85 +- 2.28 deg, and it enters the outage at 2.04 +- 2.29 deg.
    This is consistent with what about 25 m of travel under 1 m GNSS noise can resolve.
  * Only a heading sensor (dual-antenna GNSS or a magnetometer) or more motion before the
    outage would reduce it. The filter's own yaw sigma at outage entry already flags it.
* No code change to the filter. No V0.8 claim; DETECTION is FAIL.
