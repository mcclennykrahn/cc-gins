"""Evaluation of the frozen guard-covariance variants (protocol.json + amendment_1). Dev seeds only.
usage: evaluate.py out.json  (variants read from selected.json given as argv[2])"""
import sys, json, numpy as np, torch
sys.path.insert(0, '.')
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace

SEEDS = list(range(997101, 997125)) + [998520]
HOLD = set(list(range(997113, 997121)) + [997122, 997123, 997124, 998520])
RATES = (0.2, 0.5, 1.0)

def job(args):
    seed, name, kw, rate = args
    import importlib.util
    spec = importlib.util.spec_from_file_location('v2', 'results/cc_scheme_audit/detection_guard_v2/evaluate.py')
    v2 = importlib.util.module_from_spec(spec); spec.loader.exec_module(v2)
    from ccgins.learning import load, predict, WINDOW
    from ccgins.pipeline import run
    from ccgins.scenarios import make_scenario
    torch.set_num_threads(1)
    c = dict(structure='guard_nhc_colored_armed', cusum_k=6., cusum_h=100.)
    cfg = replace(v2.cfg_of(c, seed), **kw)
    net = load('results/motionnet.pt')
    sc = make_scenario(seed) if rate is None else make_scenario(seed, spoof_start=300.0, spoof_rate=rate)
    idx = np.arange(WINDOW, len(sc.truth.t), 10)
    with torch.no_grad(): mu, var = predict(net, sc.imu6(), idx)
    log = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, cfg, pred=(idx, mu, var))
    alarm = None if log.alarm_time is None else float(log.alarm_time)
    q = np.asarray(log.stat_q, float)
    print(seed, name, rate, alarm, flush=True)
    return dict(seed=seed, variant=name, rate=rate, alarm=alarm, q3_mean=float(np.nanmean(q) / 3) if q.size else None)

if __name__ == '__main__':
    variants = json.load(open(sys.argv[2]))
    jobs = []
    for name, kw in variants.items():
        jobs += [(s, name, kw, None) for s in SEEDS]
        jobs += [(s, name, kw, r) for s in SEEDS if s != 998520 for r in RATES]
    with ProcessPoolExecutor(4) as ex: res = list(ex.map(job, jobs, chunksize=1))
    json.dump(dict(variants=variants, rows=res), open(sys.argv[1], 'w'))
