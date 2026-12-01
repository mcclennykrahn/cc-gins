"""DETECTION gate v2 (CUSUM armed after the 30 s warm-up), guard-structure + CUSUM selection on validation seeds 500-503 only.

Pre-registered in protocol.json before any attack run of these candidates. The scenario,
attack (GNSS ramp from 300 s, 0.2/0.5/1.0 m/s) and noise definitions are the stage-2 ones
(ccgins.scenarios.make_scenario, unchanged). `select` freezes one candidate; `test` runs it
once on 900-909 (criteria test split) and once on fresh 996011-996030. Both refuse overwrite.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import numpy as np
import torch
from ccgins.learning import load, predict, WINDOW
from ccgins.pipeline import Config, run
from ccgins.scenarios import make_scenario

ROOT = Path(__file__).resolve().parent
BASE = dict(filter='inekf', pseudo='hybrid', corr_scale=(38.02, 61.09, 39.1),
            aci=True, aci_gamma=.05, aci_window=100, hybrid_max_kappa=10.,
            hybrid_bias_z=4., hybrid_bias_latch=True, monitor='dual',
            dr_reset_period=30., recovery_epochs=0)
STRUCTURES = {'stage2_armed': dict(monitor_arm_s=30.),
              'guard_nhc_colored_armed': dict(guard_forward='nhc', gnss_colored=True, monitor_arm_s=30.)}
GRID = [dict(cusum_k=k, cusum_h=h) for k in (3., 6.) for h in (50., 100., 200.)]
CANDIDATES = [dict(structure=s, **g) for s in STRUCTURES for g in GRID]
RATES = [0., .2, .5, 1.]
VALIDATION = list(range(500, 504))
TEST_SPLITS = {'criteria_900_909': list(range(900, 910)), 'fresh_996011_996030': list(range(996011, 996031))}


def cfg_of(c, seed):
    kw = dict(BASE, **STRUCTURES[c['structure']], cusum_k=c['cusum_k'], cusum_h=c['cusum_h'])
    return Config(init_seed=seed, **kw)


def summarize(rows):
    clean = [r for r in rows if r['rate'] == 0]
    return dict(clean_alarms=sum(r['alarm_time'] is not None for r in clean),
                clean_alarm_times=[r['alarm_time'] for r in clean],
                clean_runs=len(clean), clean_exposure_s=600 * len(clean),
                clean_gnss_epochs=sum(r['gnss_epochs'] for r in clean),
                attacks={str(rate): dict(runs=len(rr := [r for r in rows if r['rate'] == rate]),
                    detected=sum(r['delay_s'] is not None for r in rr),
                    misses=sum(r['delay_s'] is None for r in rr),
                    preattack_alarms=sum(r['alarm_time'] is not None and r['alarm_time'] < 300 for r in rr),
                    delays_s=[r['delay_s'] for r in rr]) for rate in RATES[1:]})


def eligible(s):
    return s['clean_alarms'] == 0 and all(a['misses'] == 0 and a['preattack_alarms'] == 0
                                          for a in s['attacks'].values())


def worker(args):
    seed, candidates = args
    torch.set_num_threads(1)
    net = load('results/motionnet.pt')
    rows = []
    for rate in RATES:
        sc = make_scenario(seed, spoof_start=300. if rate else None, spoof_rate=rate)
        idx = np.arange(WINDOW, len(sc.truth.t), 10)
        with torch.no_grad():
            mu, var = predict(net, sc.imu6(), idx)
        for c in candidates:
            log = run(sc.truth, sc.imu, sc.gnss, sc.imu_spec, sc.gnss_spec, cfg_of(c, seed), pred=(idx, mu, var))
            alarm = None if log.alarm_time is None else float(log.alarm_time)
            rows.append(dict(seed=seed, rate=rate, candidate=c, alarm_time=alarm,
                delay_s=alarm - 300 if rate and alarm is not None and alarm >= 300 else None,
                gnss_epochs=len(log.gnss_t),
                end_horizontal_error_m=float(np.linalg.norm(log.p_est[-1, :2] - log.p_true[-1, :2]))))
    print(f'completed seed {seed}', flush=True)
    return rows


def write(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + '\n')


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('phase', choices=['select', 'test'])
    ap.add_argument('--workers', type=int, default=2)
    args = ap.parse_args()
    if args.phase == 'select':
        if (ROOT / 'selection.json').exists():
            raise SystemExit('Selection already frozen; refusing overwrite')
        with ProcessPoolExecutor(args.workers) as pool:
            rows = sum(pool.map(worker, [(s, CANDIDATES) for s in VALIDATION]), [])
        summaries = [dict(candidate=c, summary=summarize([r for r in rows if r['candidate'] == c])) for c in CANDIDATES]
        passing = [s for s in summaries if eligible(s['summary'])]
        def rank(s):
            su = s['summary']; at = list(su['attacks'].values())
            return (su['clean_alarms'] + sum(a['preattack_alarms'] for a in at), sum(a['misses'] for a in at),
                    sum(d for a in at for d in a['delays_s'] if d is not None))
        chosen = min(passing or summaries, key=rank)
        write(ROOT / 'validation.json', dict(rows=rows, candidates=summaries))
        write(ROOT / 'selection.json', dict(validation_seeds=VALIDATION, test_splits=TEST_SPLITS,
            candidates=CANDIDATES, structures=STRUCTURES, base=BASE, duration_s=600, onset_s=300, rates=RATES,
            acceptance='zero clean alarms, zero pre-attack alarms, all attacks detected after onset; each split separately',
            ranking='passing first; then clean+pre-attack alarms, misses, total detected delay; grid order ties',
            validation_pass=bool(passing), frozen_candidate=chosen['candidate'],
            frozen_config=asdict(cfg_of(chosen['candidate'], 0)),
            checkpoint_sha256=sha('results/motionnet.pt'), evaluator_sha256=sha(__file__),
            protocol_sha256=sha(ROOT / 'protocol.json'), held_out_used_for_selection=False))
        print(json.dumps(dict(validation_pass=bool(passing), frozen=chosen['candidate'])), flush=True)
    else:
        sel = json.loads((ROOT / 'selection.json').read_text())
        if (ROOT / 'metrics.json').exists():
            raise SystemExit('Held-out artifact already exists; refusing overwrite')
        c = sel['frozen_candidate']; out = {}
        with ProcessPoolExecutor(args.workers) as pool:
            for name, seeds in TEST_SPLITS.items():
                rows = sum(pool.map(worker, [(s, [c]) for s in seeds]), [])
                out[name] = dict(rows=rows, summary=summarize(rows), pass_=eligible(summarize(rows)))
        write(ROOT / 'metrics.json', dict(selection_sha256=sha(ROOT / 'selection.json'), frozen_candidate=c,
            splits={k: dict(summary=v['summary'], split_pass=v['pass_'], rows=v['rows']) for k, v in out.items()},
            detection_pass=bool(sel['validation_pass'] and all(v['pass_'] for v in out.values()))))
        print(json.dumps({k: dict(pass_=v['pass_'], clean=v['summary']['clean_alarms'],
            misses={r: a['misses'] for r, a in v['summary']['attacks'].items()}) for k, v in out.items()}), flush=True)


if __name__ == '__main__':
    main()
