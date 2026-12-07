"""Model-only child process. It never imports the web application."""
from contextlib import redirect_stdout
from dataclasses import asdict
import json
import logging
from pathlib import Path
import sys
import tempfile

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ai_shield.worker")
protocol = sys.stdout


def send(message):
    protocol.write(json.dumps(message, allow_nan=False) + "\n")
    protocol.flush()


def main():
    try:
        # Library logs belong on stderr, never in the JSON protocol.
        with redirect_stdout(sys.stderr):
            from PIL import Image
            from ai_shield_inference import FinalAIShieldInference
            engine = FinalAIShieldInference.from_bundle(
                bundle_zip=Path(__file__).with_name("ai_shield_deployment_bundle.zip"),
                artifact_dir=Path(tempfile.gettempdir()) / "ai_shield_deployment_artifacts", device="cpu")
            for loader in (engine.load_effnet, engine.load_calibrator, engine.load_vae,
                           engine.load_vae_reference, engine.load_semantic,
                           engine.load_forensic_glm, engine.load_glm):
                loader()
            try:
                engine.load_openforensics()
            except Exception:
                # Preserve the existing neutral fallback for this optional branch.
                logger.exception("Face model unavailable; existing neutral fallback remains active")
            metrics = engine.load_metrics()
        send({"type": "ready", "metrics": metrics})
    except Exception:
        logger.exception("Model startup failed")
        send({"type": "error"})
        return

    for line in sys.stdin:
        request = json.loads(line)
        try:
            with redirect_stdout(sys.stderr):
                # Decode in the recoverable worker; preserve original resolution and EXIF handling.
                with Image.open(request["path"]) as image:
                    result = engine.predict(image)
                payload = asdict(result)
                payload["features"] = result.features.to_dict(orient="records")
            send({"type": "result", "id": request["id"], "result": payload})
        except Exception:
            logger.exception("Image inference failed")
            send({"type": "error", "id": request.get("id")})
            return


if __name__ == "__main__":
    main()
