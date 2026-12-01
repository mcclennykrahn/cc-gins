import importlib.util
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1] / 'results' / 'cc_scheme_audit' / 'detection_v3'


def _mod():
    spec = importlib.util.spec_from_file_location('det_v3', ROOT / 'evaluate.py')
    m = importlib.util.module_from_spec(spec); spec.loader.exec_module(m)
    return m


def test_v3_frozen_config_matches_v2_candidate_and_seeds_are_new():
    m = _mod()
    fc = m.check_frozen(m._v2())
    assert fc['gnss_colored'] and fc['guard_forward'] == 'nhc' and fc['monitor_arm_s'] == 30.0
    assert fc['cusum_k'] == 6.0 and fc['cusum_h'] == 100.0
    assert m.TEST == list(range(998501, 998531))
    v2sel = json.loads((ROOT.parent / 'detection_guard_v2' / 'selection.json').read_text())
    used = set(v2sel['validation_seeds']) | {s for v in v2sel['test_splits'].values() for s in v}
    assert not used & set(m.TEST)
    assert '998501-998530' in json.loads((ROOT / 'protocol.json').read_text())['test_seeds']
