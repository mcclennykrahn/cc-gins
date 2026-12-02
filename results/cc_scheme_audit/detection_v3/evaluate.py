"""DETECTION v3: one-shot confirmation of the frozen v2 candidate on brand-new seeds 998501-998530.

See protocol.json (committed before any run). No selection or tuning happens here. The worker,
scenario, attack and summary definitions are the v2 ones (imported from detection_guard_v2/evaluate.py,
whose sha256 is recorded). Refuses to overwrite metrics.json.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
import hashlib
import importlib.util
import json
import sys
from pathlib import Path

from ccgins.pipeline import Config

ROOT = Path(__file__).resolve().parent
V2 = ROOT.parent / 'detection_guard_v2' / 'evaluate.py'
VALIDATION = list(range(500, 504))
TEST = list(range(998501, 998531))


def _v2():
    spec = importlib.util.spec_from_file_location('detection_v2_eval', V2)
    m = importlib.util.module_from_spec(spec)
    sys.modules['detection_v2_eval'] = m   # so ProcessPoolExecutor can pickle m.worker
    spec.loader.exec_module(m)
    return m


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def frozen_candidate():
    return dict(structure='guard_nhc_colored_armed', cusum_k=6.0, cusum_h=100.0)


def check_frozen(v2):
    """The v2 cfg_of(candidate) must equal frozen_config.json exactly (bar init_seed)."""
    from dataclasses import asdict
    fc = json.loads((ROOT / 'frozen_config.json').read_text())
    from ccgins.pipeline import Config
    got = asdict(v2.cfg_of(frozen_candidate(), 0)); got.pop('init_seed')
    got = json.loads(json.dumps(got))
    defaults = json.loads(json.dumps(asdict(Config()))); defaults.pop('init_seed', None)
    extra = {k: got[k] for k in got if k not in fc}
    if any(extra[k] != defaults.get(k) for k in extra):
        raise SystemExit(f'frozen config new fields are not defaults: {extra}')
    got = {k: got[k] for k in fc}
    if got != fc:
        raise SystemExit(f'frozen config mismatch: {sorted(k for k in fc if fc[k] != got.get(k))}')
    sel = json.loads((ROOT.parent / 'detection_guard_v2' / 'selection.json').read_text())
    if sel['checkpoint_sha256'] != sha('results/motionnet.pt'):
        raise SystemExit('checkpoint changed since v2 freeze')
    return fc


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--workers', type=int, default=4)
    a = ap.parse_args()
    out_p = ROOT / 'metrics.json'
    if out_p.exists():
        raise SystemExit('metrics.json exists; v3 is one-shot, refusing overwrite')
    v2 = _v2(); fc = check_frozen(v2); c = frozen_candidate()
    res = {}
    with ProcessPoolExecutor(a.workers) as pool:
        for name, seeds in (('validation_500_503', VALIDATION), ('test_998501_998530', TEST)):
            rows = sum(pool.map(v2.worker, [(s, [c]) for s in seeds]), [])
            su = v2.summarize(rows)
            res[name] = dict(summary=su, split_pass=bool(v2.eligible(su)), rows=rows)
    passed = all(v['split_pass'] for v in res.values())
    out_p.write_text(json.dumps(dict(
        protocol_sha256=sha(ROOT / 'protocol.json'), evaluator_sha256=sha(__file__), v2_evaluator_sha256=sha(V2),
        frozen_config_sha256=sha(ROOT / 'frozen_config.json'), checkpoint_sha256=sha('results/motionnet.pt'),
        frozen_candidate=c, splits=res, detection_v3_pass=passed,
        confirmed_v08_changed=False), indent=2, allow_nan=False) + '\n')
    print(json.dumps({k: dict(pass_=v['split_pass'], clean=v['summary']['clean_alarms'],
          misses={r: x['misses'] for r, x in v['summary']['attacks'].items()},
          pre={r: x['preattack_alarms'] for r, x in v['summary']['attacks'].items()}) for k, v in res.items()}), flush=True)
    print('DETECTION_V3_PASS' if passed else 'DETECTION_V3_FAIL', flush=True)


if __name__ == '__main__':
    main()
