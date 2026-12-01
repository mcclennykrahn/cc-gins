"""Diagnostic: clean-run (H0) calibration of the dual-monitor statistic q on given seeds.
Usage: diagnose_detection_h0.py '{"name": {overrides}}' SEED... ; prints mean q/3, tail rate,
max CUSUM g (from 30 s). Used only on validation seeds 500-503.
"""
import sys, json, numpy as np, os
from concurrent.futures import ProcessPoolExecutor
sys.path.insert(0, '.')
def job(a):
    seed, name, kw = a
    import torch; torch.set_num_threads(1)
    from ccgins.learning import load, predict, WINDOW
    from ccgins.pipeline import Config, run
    from ccgins.scenarios import make_scenario
    BASE = dict(filter='inekf', pseudo='hybrid', corr_scale=(38.02,61.09,39.1), aci=True, aci_gamma=.05, aci_window=100,
                hybrid_max_kappa=10., hybrid_bias_z=4., hybrid_bias_latch=True, monitor='dual', dr_reset_period=30., recovery_epochs=0,
                cusum_k=3., cusum_h=1e12)
    BASE.update(kw)
    sc = make_scenario(seed)
    pred = None
    if BASE['pseudo'] in ('hybrid', 'learned_vel', 'learned_nhc'):
        net = load('results/motionnet.pt'); idx = np.arange(WINDOW, len(sc.truth.t), 10)
        with torch.no_grad(): mu, var = predict(net, sc.imu6(), idx)
        pred = (idx, mu, var)
    log = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, Config(init_seed=seed, **BASE), pred=pred)
    return seed, name, log.gnss_t.tolist(), log.stat_q.tolist()
VARS = json.loads(sys.argv[1]); seeds = [int(s) for s in sys.argv[2:]]
with ProcessPoolExecutor(8) as ex:
    res = list(ex.map(job, [(s, n, kw) for n, kw in VARS.items() for s in seeds]))
def gmax(qs, k):
    out = []
    for t, q in qs:
        g = 0; m = 0
        for x in q[t > 30]:
            g = max(0., g + x - 3 - k); m = max(m, g)
        out.append(m)
    return out
for n in VARS:
    qs = [(np.array(t), np.array(q)) for s, nn, t, q in res if nn == n]
    allq = np.concatenate([q[t > 30] for t, q in qs])
    print(n, 'n', len(allq), 'mean q/3 %.2f' % (allq.mean()/3), 'frac>11.34 %.3f (nominal .010)' % np.mean(allq > 11.34),
          'p99 %.1f' % np.percentile(allq, 99), '| max g k=3:', [round(x) for x in gmax(qs, 3)], 'k=6:', [round(x) for x in gmax(qs, 6)])
json.dump([dict(seed=s, variant=n, t=t, q=q) for s, n, t, q in res], open(os.environ.get('OUT', '/tmp/h0.json'), 'w'))
