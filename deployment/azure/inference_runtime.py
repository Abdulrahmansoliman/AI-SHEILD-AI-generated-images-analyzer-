"""One persistent model process, with bounded waits and recovery after failure."""
from __future__ import annotations

import atexit
import json
import logging
from pathlib import Path
import queue
import subprocess
import sys
import tempfile
import threading
from types import SimpleNamespace
from model_catalog import DEFAULT_MODEL, model_info

logger = logging.getLogger("ai_shield.runtime")


class InferenceTimeout(RuntimeError):
    pass


class InferenceUnavailable(RuntimeError):
    pass


class ModelRuntime:
    def __init__(self, command=None, startup_timeout=600, prediction_timeout=300):
        self.command = command or [sys.executable, "-u", str(Path(__file__).with_name("inference_worker.py"))]
        self.startup_timeout = startup_timeout
        self.prediction_timeout = prediction_timeout
        self._lock = threading.Lock()
        self._process = None
        self._reader = None
        self._messages = None
        self._metrics = {}
        self._request_id = 0
        self._active_model = None
        atexit.register(self.close)

    @staticmethod
    def _read_messages(stream, messages):
        try:
            for line in stream:
                try:
                    messages.put(json.loads(line))
                except ValueError:
                    logger.warning("Discarded non-protocol worker output")
        finally:
            messages.put({"type": "closed"})

    def _receive(self, timeout):
        try:
            message = self._messages.get(timeout=max(0, timeout))
        except queue.Empty as exc:
            raise InferenceTimeout("The model worker exceeded its time budget") from exc
        if message.get("type") == "closed":
            raise InferenceUnavailable("The model worker stopped unexpectedly")
        return message

    def _stop(self):
        process, reader = self._process, self._reader
        self._process = self._reader = self._messages = None
        self._active_model = None
        if process is None:
            return
        if process.poll() is None:
            process.terminate()
            try:
                process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait(timeout=5)
        for stream in (process.stdin, process.stdout):
            if stream:
                stream.close()
        if reader:
            reader.join(timeout=1)

    def _ensure_ready(self, model_id=DEFAULT_MODEL):
        model_info(model_id)
        if self._active_model == model_id and self._process is not None and self._process.poll() is None:
            return
        self._stop()
        self._messages = queue.Queue()
        self._process = subprocess.Popen(
            self.command + [model_id], stdin=subprocess.PIPE, stdout=subprocess.PIPE,
            text=True, encoding="utf-8", bufsize=1,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        self._reader = threading.Thread(target=self._read_messages,
                                       args=(self._process.stdout, self._messages), daemon=True)
        self._reader.start()
        try:
            message = self._receive(self.startup_timeout)
            if message.get("type") != "ready":
                raise InferenceUnavailable("The models could not initialize")
            self._metrics = message.get("metrics", {})
            self._active_model = model_id
        except Exception:
            self._stop()
            raise

    def warmup(self):
        with self._lock:
            self._ensure_ready()

    def start_background(self):
        def prepare():
            try:
                self.warmup()
                logger.info("AI Shield model worker is ready")
            except Exception:
                logger.exception("Background model preparation failed; the next request will retry")
        threading.Thread(target=prepare, name="model-warmup", daemon=True).start()

    def predict(self, image, model_id=DEFAULT_MODEL):
        # Gradio passes a cache path. PIL support is retained for local callers.
        if isinstance(image, (str, Path)):
            return self._predict_path(str(image), model_id)
        with tempfile.TemporaryDirectory(prefix="ai-shield-input-") as folder:
            path = Path(folder) / "image.png"
            image.save(path)
            return self._predict_path(str(path), model_id)

    def _predict_path(self, path, model_id):
        with self._lock:
            self._ensure_ready(model_id)
            self._request_id += 1
            request_id = self._request_id
            try:
                self._process.stdin.write(json.dumps({"id": request_id, "path": path}) + "\n")
                self._process.stdin.flush()
                message = self._receive(self.prediction_timeout)
                if message.get("id") != request_id or message.get("type") != "result":
                    raise InferenceUnavailable("The model could not complete this image")
            except Exception:
                # A timeout must kill the work, not just stop waiting for it.
                self._stop()
                raise
            import pandas as pd
            payload = message["result"]
            payload["features"] = pd.DataFrame(payload["features"])
            payload["branches"] = {key: SimpleNamespace(**branch) for key, branch in payload["branches"].items()}
            payload["image_size"] = tuple(payload["image_size"])
            return SimpleNamespace(**payload)

    def load_metrics(self):
        return self._metrics

    def close(self):
        with self._lock:
            self._stop()
