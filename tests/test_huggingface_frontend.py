"""Regression checks for presentation and UI state, with no model downloads."""
import importlib.util
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

frontend_dir = Path(__file__).resolve().parents[1] / "deployment" / "huggingface"
sys.path.insert(0, str(frontend_dir))
import pandas as pd
from PIL import Image
spec = importlib.util.spec_from_file_location("ai_shield_hf_frontend", frontend_dir / "app.py")
app = importlib.util.module_from_spec(spec)
spec.loader.exec_module(app)
import ui


def result_fixture():
    return SimpleNamespace(
        final_prob_fake=.73, forensic_prob_fake=.64, forensic_label="Fake",
        forensic_threshold=.5, threshold=.42, image_size=(640, 480),
        features=pd.DataFrame([{"effnet": .65, "vae": .18}]),
        branches={
            "effnet": SimpleNamespace(name="EfficientNet", score=.65, status="ok"),
            "vae": SimpleNamespace(name="VAE", score=.18, status="ok"),
            "face_gate": SimpleNamespace(name="Face gate", score=0., status="no face"),
            "openforensics": SimpleNamespace(name="OpenForensics", score=.5, status="neutral"),
            "semantic": SimpleNamespace(name="Semantic", score=.81, status="ok"),
        },
    )


class FrontendChecks(unittest.TestCase):
    def test_threshold_changes_label_without_rerunning_model(self):
        result = result_fixture()
        with patch.object(app, "load_engine", side_effect=AssertionError("Must not reload")):
            low, _ = app.update_threshold(result, .42)
            high, frame = app.update_threshold(result, .9)
        self.assertIn("Likely AI-generated", low)
        self.assertIn("Likely real", high)
        self.assertIn("73.0%", low)
        self.assertIn("73.0%", high)
        self.assertEqual(frame.iloc[1]["decision"], "Real")

    def test_new_upload_clears_previous_state_tables_and_download(self):
        output = app.on_image_change(Image.new("RGB", (640, 480)))
        self.assertIn("Ready to analyze", output[0])
        self.assertIsNone(output[1])
        self.assertEqual(output[2], ui.EMPTY_EVIDENCE)
        self.assertIsNone(output[3]["value"])
        self.assertFalse(output[3]["interactive"])
        self.assertTrue(all(table.empty for table in output[4:]))

    def test_neutral_face_score_is_not_presented_as_evidence(self):
        html = ui.evidence_html(result_fixture())
        self.assertIn("Not applied", html)
        self.assertIn("neutral value is not evidence", html)
        self.assertIn("not an AI probability", html)

    def test_backend_text_is_escaped(self):
        result = result_fixture()
        result.branches["semantic"].status = '<img src=x onerror="alert(1)">'
        self.assertNotIn('<img src=x', ui.evidence_html(result))
        self.assertIn('&lt;img', ui.evidence_html(result))
        self.assertNotIn('<script>', ui.error_html('<script>bad()</script>'))

    def test_invalid_score_is_never_presented_as_real(self):
        result = result_fixture()
        result.final_prob_fake = float("nan")
        html = ui.summary_html(result, .42)
        self.assertIn('role="alert"', html)
        self.assertNotIn("Likely real", html)

    def test_downloads_use_current_threshold_and_unique_files(self):
        result = result_fixture()
        staging = []
        original_copy = app.download_report.move_resource_to_block_cache
        def track_copy(path):
            staging.append(Path(path).parent)
            return original_copy(path)
        with patch.object(app.download_report, "move_resource_to_block_cache", side_effect=track_copy):
            _, first = app.build_details(result, .42)
            _, second = app.build_details(result, .9)
        a = json.loads(Path(first["value"]).read_text())
        b = json.loads(Path(second["value"]).read_text())
        self.assertNotEqual(first["value"], second["value"])
        self.assertEqual(a["prediction"], "Fake")
        self.assertEqual(b["prediction"], "Real")
        self.assertEqual(b["fake_probability"], .73)
        self.assertEqual(b["decision_threshold"], .9)
        self.assertTrue(all(not path.exists() for path in staging))
        self.assertIn(first["value"], app.download_report.temp_files)

    def test_filepath_upload_does_not_decode_full_image(self):
        from gradio.data_classes import ImageData
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "large.png"
            # Above common arbitrary limits: 20 MP. No pixel rejection is added.
            Image.new("RGB", (5000, 4000)).save(path)
            with patch.object(Image.Image, "load", side_effect=AssertionError("Must not decode in web process")):
                actual = app.image_input.preprocess(ImageData(path=str(path)))
                html = ui.ready_html(actual)
            self.assertEqual(actual, str(path))
            self.assertIn("5,000 × 4,000", html)

    def test_report_cache_is_served_after_staging_cleanup(self):
        from fastapi.testclient import TestClient
        _, update = app.build_details(result_fixture(), .42)
        with TestClient(app.demo.app) as client:
            response = client.get('/gradio_api/file=' + update['value'])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['fake_probability'], .73)

    def test_timeout_clears_result_and_explains_retry(self):
        from inference_runtime import InferenceTimeout
        engine = SimpleNamespace(predict=lambda image: (_ for _ in ()).throw(InferenceTimeout()))
        with patch.object(app, "load_engine", return_value=engine), self.assertLogs("ai_shield.frontend", level="ERROR"):
            output = app.predict("sample.png", .42, progress=lambda *a, **kw: None)
        self.assertIsNone(output[-1])
        self.assertIn("worker has been reset", output[0])

    def test_original_predict_contract_and_real_model_call(self):
        result = result_fixture()
        engine = SimpleNamespace(predict=lambda image: result, load_metrics=lambda: {"models": {}})
        image = Image.new("RGB", (640, 480))
        with patch.object(app, "load_engine", return_value=engine):
            output = app.predict(image, .42, progress=lambda *a, **kw: None)
        self.assertEqual(len(output), 7)
        self.assertIs(output[1], image)
        self.assertIs(output[-1], result)
        self.assertEqual(output[2].iloc[1]["fake probability"], "73.0%")

    def test_failure_and_empty_upload_never_keep_old_result(self):
        output = app.predict(None, .42, progress=lambda *a, **kw: None)
        self.assertIsNone(output[-1])
        self.assertIn("Choose an image first", output[0])
        with patch.object(app, "load_engine", side_effect=RuntimeError("internal path /private/secret")):
            with self.assertLogs("ai_shield.frontend", level="ERROR"):
                output = app.predict(Image.new("RGB", (32, 32)), .42, progress=lambda *a, **kw: None)
        self.assertIsNone(output[-1])
        self.assertNotIn("/private/secret", output[0])
        self.assertIn("could not finish", output[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
