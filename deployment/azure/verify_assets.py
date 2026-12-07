"""Verify inference assets against the completed training runs."""
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f, 'sha256').hexdigest()


def verify():
    adapted = ROOT / 'assets/adapted'
    lock = json.loads((adapted / 'selection_lock.json').read_text())['files']
    checked = {}
    for name in ('effnet_adapted.pt', 'semantic_adapted.pt', 'adapted_full_calibrator.joblib',
                 'adapted_full_fusion.joblib', 'adapted_full_selection.json', 'input_hashes.json'):
        path = adapted / name
        if digest(path) != lock[name]:
            raise RuntimeError('Adapted artifact mismatch: ' + name)
        checked[str(path.relative_to(ROOT))] = lock[name]
    inputs = json.loads((adapted / 'input_hashes.json').read_text())
    paths = {'vae': 'vae/vae_real_only_tinygenimage_v1_best.pt',
             'vae_reference_errors': 'vae/vae_reconstruction_errors.npz',
             'openforensics_h5': 'openforensics/dffnetv2B0.h5',
             'openforensics_json': 'openforensics/dffnetv2B0.json'}
    for key, name in paths.items():
        path = ROOT / 'assets' / name
        if digest(path) != inputs[key]['sha256']:
            raise RuntimeError('Frozen auxiliary mismatch: ' + name)
        checked[str(path.relative_to(ROOT))] = inputs[key]['sha256']
    from backend.detector import load_verified_config
    cf = load_verified_config(ROOT / 'assets/cf')
    if digest(ROOT / 'assets/cf/best.pt') != cf['checkpoint']['sha256']:
        raise RuntimeError('CF checkpoint mismatch')
    checked['assets/cf/best.pt'] = cf['checkpoint']['sha256']
    return checked


if __name__ == '__main__':
    print(json.dumps({'verified_artifacts': verify()}, indent=2))
