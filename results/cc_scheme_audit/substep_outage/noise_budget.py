"""Measured speed-dependent process-noise mismatch, no navigation tuning."""
import json
from pathlib import Path
import numpy as np
from ccgins.cli import load_config, _build_inputs
from ccgins.filters import NoiseParams
from ccgins.timing import in_window

out = Path(__file__).parent
raw = load_config('configs/example_sim.yaml')
rows = []
for seed in (900, 132001, 132002):
    truth, imu, gnss, spec, gs = _build_inputs(raw, seed_override=seed)
    nominal = NoiseParams.from_spec(spec, dt=truth.dt)
    d = spec.densities()
    speed = np.abs(truth.v_body[:, 0])
    # Match simulate_imu exactly: sum sample standard deviations, then square.
    actual_g = (d['gyro'] + spec.vib_gyro_per_mps*np.pi/180*speed*np.sqrt(truth.dt))**2
    actual_a = (d['accel'] + spec.vib_accel_per_mps*speed*np.sqrt(truth.dt))**2
    for start, end in ((30,60),(60,90),(90,120),(120,180)):
        mask = in_window(truth.t, start, end)
        rows.append(dict(seed=seed,start=start,end=end,mean_speed=float(speed[mask].mean()),
                         gyro_true_to_nominal_variance=float(actual_g[mask].mean()/nominal.gyro**2),
                         accel_true_to_nominal_variance=float(actual_a[mask].mean()/nominal.accel**2)))
(out/'noise_budget.json').write_text(json.dumps(dict(rows=rows),indent=2)+'\n')
