# Independent streaming epoch review

Initial review FAIL. A stale GNSS fix arriving after the first delayed IMU sample could still be queued while the processed clock was unset. Flushing then dequeued the IMU and wrote startup metadata before the new baseline guard rejected the epoch. The reviewer reproduced the partial mutation.

Final review PASS. The learned path now rejects the stale fix before insertion or bookkeeping and retains the first IMU for normal flush. It uses the baseline timestamp tolerance. The baseline rejection precedes clock/state mutation and permits retry with a compatible first epoch. The reviewer independently confirmed the parent accepted all three nonfinite IMU epochs and checked the learned factory's shared Earth resolver fix.

Separate verification recomputed batch H/V RMSE, H peak and H SSE from signed traces. The reviewer reproduced the parent-versus-candidate valid streaming evidence byte for byte on all three seeds. A separate exact-parent learned replay matched every exposed state field over 21 epochs for each of default, gravity-only, Earth-rate-only and combined settings. The final focused Earth and delayed-start cases passed 3 tests in 1.29 s. Review covered the bounded correctness fixes and measured replay evidence. DETECTION remains FAIL.
