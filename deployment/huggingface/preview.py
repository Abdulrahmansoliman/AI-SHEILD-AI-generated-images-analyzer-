"""Local frontend preview using the existing public Space as its model backend.

The Space's legacy API rounds displayed probabilities to one decimal percent.
This adapter is for UI review; production uses the original full-precision engine.
"""
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

frontend_dir = Path(__file__).parent / "redesign"
sys.path.insert(0, str(frontend_dir if frontend_dir.exists() else Path(__file__).parent))
import pandas as pd
from gradio_client import Client, handle_file
os.environ["AI_SHIELD_LOCAL_PREVIEW"] = "1"
import app


def frame(payload):
    return pd.DataFrame(payload["data"], columns=payload["headers"])


def number(value):
    if value in (None, "N/A"):
        return None
    return float(str(value).replace("%", "")) / 100


class ExistingSpaceEngine:
    def __init__(self):
        self.client = None
        self.metrics = pd.DataFrame()

    def predict(self, image):
        if self.client is None:
            self.client = Client("AbdelrahmanSoliman/AI_sheild", verbose=False)
        with tempfile.TemporaryDirectory(prefix="ai-shield-preview-") as folder:
            path = Path(folder) / "image.png"
            if isinstance(image, (str, Path)):
                path = Path(image)
                from PIL import Image
                with Image.open(path) as source:
                    image_size = source.size
            else:
                image.save(path)
                image_size = image.size
            response = self.client.predict(handle_file(str(path)), .42, api_name="/predict")
        if len(response) != 6:
            raise RuntimeError("Unexpected response from the existing Space")
        scores, branches, features, self.metrics = map(frame, response[2:])
        if len(scores) != 2:
            raise RuntimeError("The existing Space could not complete the analysis")
        branch_map = {}
        keys = ["effnet", "vae", "face_gate", "openforensics", "semantic"]
        for key, row in zip(keys, branches.to_dict(orient="records")):
            branch_map[key] = SimpleNamespace(name=row["branch"], score=number(row["value"]), status=row["status"])
        return SimpleNamespace(
            final_prob_fake=number(scores.iloc[1]["fake probability"]),
            forensic_prob_fake=number(scores.iloc[0]["fake probability"]),
            forensic_label=scores.iloc[0]["decision"], forensic_threshold=number(scores.iloc[0]["threshold"]),
            threshold=.42, image_size=image_size, branches=branch_map,
            features=pd.DataFrame([{str(row["feature"]): float(row["value"]) for row in features.to_dict(orient="records")}]),
        )

    def load_metrics(self):
        names = ["effnet_calibrated", "semantic_vit", "forensic_only_glm", "full_forensic_semantic_glm"]
        return {"models": {key: {"test": {str(k).lower(): v for k, v in row.items() if k != "model"}}
                           for key, row in zip(names, self.metrics.to_dict(orient="records"))}}


engine = ExistingSpaceEngine()
app.load_engine = lambda: engine
if __name__ == "__main__":
    app.demo.queue(max_size=12).launch(server_name="127.0.0.1", server_port=7863,
                                      show_error=False, max_file_size="20mb", ssr_mode=False,
                                      quiet=True, inbrowser=False)
