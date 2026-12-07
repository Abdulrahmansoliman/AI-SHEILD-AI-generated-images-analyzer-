# AI Shield Hugging Face frontend

The Gradio 5.49.1 interface for the existing `AbdelrahmanSoliman/AI_sheild` Space.
This folder is distinct from the older Streamlit entry points in the repository.
The frontend uses a dark graphite palette in both system theme modes, Space
Grotesk headings, and a custom SVG that illustrates image-pattern inspection.
The illustration is explicitly labeled and never presented as model output.

## Update the existing Space

Run from the repository root:

```sh
python scripts/package_hf_frontend.py --output .local/ai-shield-frontend-update.zip
```

Extract and upload all eight files to the Space repository root. The package
contains the UI, original inference wrapper with pinned asset loading, worker,
runtime supervisor, requirements, and Space metadata. `README.space.md` is mapped
to `README.md` in the archive; this development guide is not uploaded.

Keep the existing `ai_shield_deployment_bundle.zip`. The Space remains on Gradio
5.49.1 and Python 3.11, using the platform's normal server configuration.

The redesign preserves the current forensic + semantic fusion model. It does
not switch to Community Forensics or change model weights, preprocessing, scores,
or the default 0.42 decision threshold. The `/predict` endpoint retains its two
inputs and six public outputs; presentation HTML and table wording are updated.

## Local preview with the existing model service

Use Python 3.11 or 3.12 in a dedicated environment:

```sh
python -m pip install -r deployment/huggingface/requirements-preview.txt
python deployment/huggingface/preview.py
```

Open `http://127.0.0.1:7863`. A banner identifies this as a local design preview;
changing local files does not update the public Space. The preview listens on
localhost only. Uploaded images
are sent to the existing public Hugging Face Space for inference. No local model
download is needed. Inference availability depends on that Space.

The existing public API returns probabilities rounded to one decimal percent.
The preview adapter uses those returned values, so a threshold very close to a
score may behave differently at a rounding boundary. The deployed frontend calls
the original inference engine in its worker and retains full precision.

## Behavior

- A new upload or Clear discards the previous result and disables report download.
- The image and action buttons are disabled while analysis runs.
- Threshold changes update the decision and report without rerunning inference.
- Face-model neutral values are shown as not applied when no valid face exists.
- Anomaly percentiles and applicability checks are explicitly distinguished from
  AI-generation probabilities.
- Reports contain numeric scores, the active threshold, branch evidence and model
  features. Different report contents get separate cached files; Gradio expires cached downloads after an hour and staging folders are removed immediately.
- Exceptions are logged server-side; stack traces are not displayed to visitors.
- Layout rules cover desktop and narrow screens, keyboard focus, and reduced motion.

## Checks

```sh
python -m unittest discover -s tests -p "test_huggingface_*.py" -v
```

The tests use an injected engine fixture. They check UI state and presentation,
not detector accuracy. The local preview was additionally exercised through the
public inference API with a synthetic test image.

The dark revision was inspected in the browser. This caught and corrected Gradio
link-style overrides and extra wrapper padding. The eight behavior checks passed;
the model engine and prediction contract are unchanged by the visual revision.

## Runtime reliability

Model preparation starts in the background when the Space launches. The ViT
backbone, config and processor are preloaded during the build at the revision
specified in `README.space.md`; runtime loading uses that local cache in Spaces.
The required package versions come from the successful 07fb64e build. This pins
direct model and web dependencies, not every transitive package in the base image.

The persistent worker loads all branches once. Startup has a 10-minute budget;
each prediction has a 5-minute budget. A timeout or model failure terminates and
reaps that worker. The next request starts a fresh one without restarting the web
app. The existing optional face-model neutral fallback is retained. Gradio queues
up to 12 requests and runs one inference at a time. Free Space inactivity sleep
and container-wide resource limits remain controlled by Hugging Face.

The upload component passes a file path with `image_mode=None`: the web process
reads metadata without decoding/copying the full image. The worker retains the
original EXIF handling, RGB conversion, resolution and model preprocessing. No
new pixel-count restriction or smaller upload limit is introduced; the existing
20 MB upload setting remains. Library image validation still applies.

Progress is restricted to the report component and anchored to its bounds.
Fast upload/state/report callbacks do not show competing progress overlays.
The threshold control is disabled during inference to prevent result races.

Four subprocess checks exercise persistent reuse, hard timeout cleanup, crashes,
model errors and subsequent recovery. Eleven frontend checks cover existing state,
scores and escaping plus staging cleanup, a 20 MP header-only upload, HTTP report serving and timeout
feedback. These are reliability checks, not an evaluation of detector accuracy.
