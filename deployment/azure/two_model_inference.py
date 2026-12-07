"""CPU adapters for two separately evaluated detectors; no score averaging."""
import json
from pathlib import Path
from types import SimpleNamespace

from model_catalog import model_info

ROOT = Path(__file__).resolve().parent


def base_result(path, model_id, score, features, branches, identity):
    from PIL import Image
    from verify_assets import digest
    with Image.open(path) as image:
        size = image.size
    info = model_info(model_id)
    return dict(model_id=model_id, model_name=info['name'], detector_id=info['detector_id'],
                final_prob_fake=float(score), threshold=info['threshold'],
                image_size=size, features=[features], branches=branches,
                identity=identity, upload_sha256=digest(Path(path)))


def branch(name, score, status='Applied'):
    return dict(name=name, score=float(score), status=status)


class CFEngine:
    def __init__(self):
        from backend.detector import CFDetector
        self.detector = CFDetector(ROOT / 'assets/cf')

    def predict(self, path):
        result = self.detector.predict(Path(path))
        return base_result(path, 'community_forensics', result['ai_score'],
                           {'logit': result['logit']},
                           {'community_forensics': branch('Community Forensics', result['ai_score'])},
                           self.detector.identity)


class AdaptedEngine:
    def __init__(self):
        import torch
        import joblib
        from transformers import AutoImageProcessor, ViTConfig, ViTModel
        from src.ai_shield_adaptation_models import EfficientNetBinaryClassifier, ViTSemanticAttentionClassifier
        from src.ai_shield_full_adaptation import FrozenAuxiliary, FullPredictor
        torch.set_num_threads(2)
        run = ROOT / 'assets/adapted'
        effnet = EfficientNetBinaryClassifier()
        semantic = ViTSemanticAttentionClassifier(ViTModel(ViTConfig.from_pretrained(ROOT / 'assets/backbone')))
        models = {'effnet': effnet, 'semantic': semantic}
        for name, model in models.items():
            payload = torch.load(run / (name + '_adapted.pt'), map_location='cpu', weights_only=True)
            model.load_state_dict(payload['model_state'], strict=True)
            model.requires_grad_(False).eval()
            del payload
        processor = AutoImageProcessor.from_pretrained(ROOT / 'assets/backbone', use_fast=True)
        extras = {
            'vae': ROOT / 'assets/vae/vae_real_only_tinygenimage_v1_best.pt',
            'vae_reference_errors': ROOT / 'assets/vae/vae_reconstruction_errors.npz',
            'openforensics_json': ROOT / 'assets/openforensics/dffnetv2B0.json',
            'openforensics_h5': ROOT / 'assets/openforensics/dffnetv2B0.h5',
        }
        self.calibrator = joblib.load(run / 'adapted_full_calibrator.joblib')
        self.fusion = joblib.load(run / 'adapted_full_fusion.joblib')
        batch = json.loads((run / 'experiment_plan.json').read_text())['config']['batch_size']
        self.predictor = FullPredictor(models, processor, FrozenAuxiliary(SimpleNamespace(extras=extras)),
                                      self.calibrator, self.fusion, 'cpu', semantic_batch_size=batch)
        from src.ai_shield_full_adaptation import FULL_FEATURES
        if list(self.fusion.feature_names_in_) != FULL_FEATURES:
            raise RuntimeError('Fusion feature order mismatch')
        self.identity = {'run': '20261026T132144Z_58c9dad3', 'semantic_batch_size': batch,
                         'checkpoint_sha256': {k: v for k, v in json.loads((run / 'selection_lock.json').read_text())['files'].items()
                                               if k in ('effnet_adapted.pt', 'semantic_adapted.pt', 'adapted_full_fusion.joblib', 'adapted_full_calibrator.joblib')}}

    def predict(self, path):
        # Capture the exact feature frame used by the original FullPredictor,
        # without rewriting its preprocessing or seeded VAE computation.
        captured = {}
        fusion = self.fusion
        class CaptureFusion:
            def predict_proba(self, values):
                captured.update(values.iloc[0].to_dict())
                return fusion.predict_proba(values)
        self.predictor.fusion = CaptureFusion()
        try:
            score = self.predictor.predict(path)
        finally:
            self.predictor.fusion = fusion
        r = captured
        return base_result(path, 'forensic_semantic', score, r, {
            'effnet': branch('Fine-tuned EfficientNet', r['effnet_calibrated_prob']),
            'vae': branch('Frozen VAE', r['vae_recon_percentile']),
            'face_gate': branch('Face detection', r['face_present']),
            'openforensics': branch('OpenForensics', r['openforensics_prob_fake'], 'Applied' if r['face_present'] else 'No valid face'),
            'semantic': branch('Fine-tuned semantic attention', r['semantic_vit_prob']),
        }, self.identity)


def load_model(model_id):
    model_info(model_id)
    from verify_assets import verify
    verify()
    return CFEngine() if model_id == 'community_forensics' else AdaptedEngine()
