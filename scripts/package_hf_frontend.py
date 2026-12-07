"""Package the UI and runtime update for the existing AI Shield Space.

The 555 MB deployment bundle remains in the Space and is not repackaged.
"""
import argparse
from pathlib import Path
import zipfile

FILES = {name: name for name in ("app.py", "ui.py", "styles.css", "ai_shield_inference.py",
                                "inference_runtime.py", "inference_worker.py", "requirements.txt")}
FILES["README.space.md"] = "README.md"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source = Path(__file__).resolve().parents[1] / "deployment" / "huggingface"
    for name in FILES:
        if not (source / name).is_file():
            raise FileNotFoundError(source / name)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(args.output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        for name, destination in FILES.items():
            archive.write(source / name, arcname=destination)
    print(f"Packaged {len(FILES)} deployment files: {args.output.resolve()}")


if __name__ == "__main__":
    main()
