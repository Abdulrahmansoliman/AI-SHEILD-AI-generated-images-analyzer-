"""Exercise real subprocess recovery without downloading model weights."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "deployment" / "huggingface"))
from inference_runtime import ModelRuntime, InferenceTimeout, InferenceUnavailable

WORKER = '''
import json, os, sys, time
if "startup-hang" in sys.argv:
    time.sleep(30)
print(json.dumps({"type":"ready", "metrics":{"models":{}}}), flush=True)
for line in sys.stdin:
    request = json.loads(line)
    if request["path"] == "hang":
        time.sleep(30)
    if request["path"] == "crash":
        os._exit(3)
    if request["path"] == "error":
        print(json.dumps({"type":"error", "id":request["id"]}), flush=True)
        continue
    payload = {"final_prob_fake":0.73, "features":[{"effnet":0.65}],
               "branches":{"effnet":{"name":"EffNet", "score":0.65, "status":"ok"}},
               "image_size":[640,480]}
    print(json.dumps({"type":"result", "id":request["id"], "result":payload}), flush=True)
'''


class RuntimeChecks(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.worker = Path(self.folder.name) / "worker.py"
        self.worker.write_text(WORKER, encoding="utf-8")
        self.runtime = ModelRuntime([sys.executable, "-u", str(self.worker)], startup_timeout=5, prediction_timeout=.3)

    def tearDown(self):
        self.runtime.close()
        self.folder.cleanup()

    def test_persistent_process_and_result_roundtrip(self):
        result = self.runtime.predict("image.png")
        process = self.runtime._process
        self.assertEqual(result.final_prob_fake, .73)
        self.assertEqual(result.features.iloc[0].effnet, .65)
        self.assertEqual(result.image_size, (640, 480))
        self.runtime.predict("another.png")
        self.assertIs(self.runtime._process, process)

    def test_timeout_reaps_worker_and_next_request_recovers(self):
        self.runtime.warmup()
        process = self.runtime._process
        with self.assertRaises(InferenceTimeout):
            self.runtime.predict("hang")
        self.assertIsNotNone(process.poll())
        self.assertIsNone(self.runtime._process)
        self.assertEqual(self.runtime.predict("image.png").final_prob_fake, .73)
        self.assertNotEqual(self.runtime._process.pid, process.pid)

    def test_crash_and_model_error_both_recover(self):
        for path in ("crash", "error"):
            with self.subTest(path=path):
                with self.assertRaises(InferenceUnavailable):
                    self.runtime.predict(path)
                self.assertIsNone(self.runtime._process)
                self.assertEqual(self.runtime.predict("good.png").final_prob_fake, .73)

    def test_startup_timeout_can_retry(self):
        self.runtime.command.append("startup-hang")
        self.runtime.startup_timeout = .3
        with self.assertRaises(InferenceTimeout):
            self.runtime.warmup()
        self.assertIsNone(self.runtime._process)
        self.runtime.command.pop()
        self.runtime.startup_timeout = 5
        self.runtime.warmup()
        self.assertIsNone(self.runtime._process.poll())


if __name__ == "__main__":
    unittest.main(verbosity=2)
