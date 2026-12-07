"""Public detector identities and frozen validation operating points."""
DEFAULT_MODEL = "community_forensics"
MODELS = {
    "community_forensics": {
        "name": "Community Forensics · fine-tuned",
        "threshold": 0.6339887976646423,
        "detector_id": "cf_finetune_v1_max_f1",
        "description": "Recommended starting point. Our fine-tuned Community Forensics detector looks for learned patterns of AI generation.",
        "test_accuracy": 0.9515625, "unseen_accuracy": 0.9660421545667447,
    },
    "forensic_semantic": {
        "name": "AI Shield · forensic + semantic",
        "threshold": 0.36611184909624206,
        "detector_id": "adapted_full_20261026T132144Z_58c9dad3",
        "description": "Our fine-tuned original pipeline combines texture, image anomalies, facial details, and visual context. Includes a breakdown of its signals.",
        "test_accuracy": 0.8234375, "unseen_accuracy": 0.8384074941451991,
    },
}


def model_info(model_id):
    if model_id not in MODELS:
        raise ValueError("Unknown detector")
    return MODELS[model_id]
