"""AI Shield's Hugging Face frontend. Run with Gradio 5.49.1."""
from __future__ import annotations

from functools import lru_cache
import json
import logging
import os
from pathlib import Path
import tempfile
from model_catalog import MODELS, DEFAULT_MODEL, model_info

import gradio as gr
import pandas as pd
from PIL import Image

from ui import (NAV, HERO, UPLOAD_HEADING, EMPTY_REPORT, EMPTY_EVIDENCE,
                HOW_IT_WORKS, BRANCH_INFO, summary_html, ready_html, error_html,
                evidence_html, safe_score, icon)

SPACE_DIR = Path(__file__).resolve().parent
DEFAULT_THRESHOLD = MODELS[DEFAULT_MODEL]['threshold']
logger = logging.getLogger("ai_shield.frontend")
CSS = (SPACE_DIR / "styles.css").read_text(encoding="utf-8")


@lru_cache(maxsize=1)
def load_engine():
    from inference_runtime import ModelRuntime
    return ModelRuntime()


def percent(value):
    value = safe_score(value)
    return "N/A" if value is None else f"{value:.1%}"


def branch_frame(result):
    rows = []
    for key, branch in result.branches.items():
        name, subtitle, unit, explanation = BRANCH_INFO.get(key, (branch.name, "Model", "Score", "Supporting signal."))
        rows.append({"branch": name, "value": percent(branch.score), "value type": unit,
                     "status": branch.status, "how to read it": explanation})
    return pd.DataFrame(rows)


def feature_frame(result):
    frame = result.features.T.reset_index()
    frame.columns = ["feature", "value"]
    frame["value"] = frame["value"].astype(float).round(6)
    return frame


def final_frame(result, decision_threshold):
    return pd.DataFrame([{'model': result.model_name, 'AI-generation score': result.final_prob_fake,
                         'decision': 'Likely AI-generated' if result.final_prob_fake >= float(decision_threshold) else 'Below AI threshold',
                         'threshold': float(decision_threshold), 'detector ID': result.detector_id}])


def metrics_frame(model_id):
    info = model_info(model_id)
    return pd.DataFrame([
        {'model': info['name'], 'evaluation': 'Main test (640 images)', 'accuracy': percent(info['test_accuracy'])},
        {'model': info['name'], 'evaluation': 'Held-out generator (854 images)', 'accuracy': percent(info['unseen_accuracy'])},
    ])


def predict(image: str | Image.Image, decision_threshold: float, model_id=DEFAULT_MODEL, progress=gr.Progress()):
    """Run the selected, separately evaluated detector."""
    if image is None:
        return error_html("Choose an image first, then select Analyze image."), None, *[pd.DataFrame() for _ in range(4)], None
    try:
        threshold = float(decision_threshold)
        info = model_info(model_id)
        if safe_score(threshold) is None or not 0 <= threshold <= 1:
            raise ValueError("Invalid threshold")
        progress(.05, desc="Preparing the models · first analysis can take longer")
        engine = load_engine()
        progress(.22, desc="Examining forensic signals and visual context")
        result = engine.predict(image, model_id)
        progress(.92, desc="Putting your evidence together")
        output = (summary_html(result, threshold), image, final_frame(result, threshold),
                  branch_frame(result), feature_frame(result), metrics_frame(model_id), result)
        progress(1, desc="Analysis complete")
        return output
    except Exception as exc:
        from inference_runtime import InferenceTimeout
        logger.exception("AI Shield inference failed")
        if isinstance(exc, InferenceTimeout):
            return (error_html("This analysis took too long. The model worker has been reset; please try again."),
                    image, *[pd.DataFrame() for _ in range(4)], None)
        return (error_html("The analysis could not finish. Please retry in a moment. If it keeps happening, the model service may need attention."),
                image, *[pd.DataFrame() for _ in range(4)], None)


def update_threshold(result, decision_threshold):
    if result is None:
        return gr.skip(), pd.DataFrame()
    return summary_html(result, decision_threshold), final_frame(result, decision_threshold)


def report_data(result, threshold):
    return {
        "application": "AI Shield", "model": result.model_name, "model_id": result.model_id,
        "detector_id": result.detector_id, "identity": result.identity,
        "upload_sha256": result.upload_sha256,
        "prediction": "likely_ai_generated" if result.final_prob_fake >= float(threshold) else "below_ai_threshold",
        "ai_score": float(result.final_prob_fake), "decision_threshold": float(threshold),
        "training_threshold": float(result.threshold), "image_size": list(result.image_size),
        "branches": {key: {"name": branch.name, "score": safe_score(branch.score), "status": str(branch.status)}
                     for key, branch in result.branches.items()},
        "features": feature_frame(result).to_dict(orient="records"),
        "note": "Research estimate, not proof of image origin. Branch scores represent different kinds of evidence.",
    }


def build_details(result, threshold):
    if result is None:
        return EMPTY_EVIDENCE, gr.update(value=None, interactive=False)
    # Gradio owns the downloadable copy and expires it with delete_cache.
    # Remove our staging directory immediately, including on serialization errors.
    with tempfile.TemporaryDirectory(prefix="ai-shield-report-") as folder:
        path = Path(folder) / "ai-shield-report.json"
        path.write_text(json.dumps(report_data(result, threshold), indent=2, allow_nan=False), encoding="utf-8")
        cached_path = download_report.move_resource_to_block_cache(str(path))
    return evidence_html(result), gr.update(value=cached_path, interactive=True)


def on_image_change(image):
    # Never leave a previous image's result attached to a new upload.
    return ready_html(image), None, EMPTY_EVIDENCE, gr.update(value=None, interactive=False), *[pd.DataFrame() for _ in range(4)]


def clear_image(model_id):
    return None, model_info(model_id)['threshold']


def on_model_change(model_id, image):
    info = model_info(model_id)
    return (gr.update(value=info['threshold'], info=f"Validation default: {info['threshold']:.6f}. Lower values flag more images."),
            info['description'], *on_image_change(image))


def original_upload(data):
    # Preserve the exact uploaded bytes: the adapted VAE seeds its draw from the
    # file hash, and each detector has its own frozen orientation preprocessing.
    if data is None:
        return None
    with Image.open(data.path) as source:
        source.verify()
    return data.path


def set_busy():
    return tuple(gr.update(interactive=False) for _ in range(5))


def set_ready():
    return tuple(gr.update(interactive=True) for _ in range(5))


theme = gr.themes.Base(primary_hue="blue", neutral_hue="slate", font=[gr.themes.GoogleFont("DM Sans"), "sans-serif"]).set(
    body_background_fill="#080c13", body_background_fill_dark="#080c13",
    body_text_color="#ecf2fc", body_text_color_dark="#ecf2fc",
    block_background_fill="#111823", block_background_fill_dark="#111823",
    background_fill_primary="#111823", background_fill_primary_dark="#111823",
    background_fill_secondary="#192231", background_fill_secondary_dark="#192231",
    input_background_fill="#080c13", input_background_fill_dark="#080c13",
)

with gr.Blocks(css=CSS, theme=theme, title="AI Shield · See what the eye misses", delete_cache=(3600, 3600)) as demo:
    result_state = gr.State(value=None)
    if os.getenv("AI_SHIELD_LOCAL_PREVIEW") == "1":
        gr.HTML('<div class="local-preview-note">Local preview of AI Shield</div>')
    gr.HTML(NAV, elem_id="site-navigation")
    gr.HTML(HERO, elem_id="site-hero")
    gr.HTML('<div class="workspace-heading"><h2>Put your image in focus.</h2><p>Upload an image. Inspect the signals. Explore the evidence.</p></div>', elem_id="workspace-heading")

    with gr.Row(elem_id="analysis-workspace", equal_height=True):
        with gr.Column(scale=6, min_width=300, elem_id="upload-panel"):
            gr.HTML(UPLOAD_HEADING)
            model_choice = gr.Radio(choices=[(v['name'], k) for k, v in MODELS.items()], value=DEFAULT_MODEL,
                                    label="Choose your detector", elem_id="model-selector")
            model_description = gr.Markdown(MODELS[DEFAULT_MODEL]['description'], elem_id="model-description")
            image_input = gr.Image(type="filepath", image_mode=None, sources=["upload"], label="Image to analyze", show_label=False,
                                   height=290, format="png", elem_id="image-upload", show_download_button=False)
            image_input.preprocess = original_upload
            gr.HTML('<div class="upload-hint"><span>Drop an image or click to browse</span><span>JPG, PNG, WebP</span></div>')
            with gr.Row(elem_id="action-row"):
                run_button = gr.Button("Analyze image", variant="primary", size="lg", elem_id="analyze-button", scale=5)
                clear_button = gr.Button("Clear", size="lg", elem_id="clear-button", scale=1, min_width=74)
            gr.HTML(f'<div class="upload-footnote">{icon("info", 14)}<span>The first analysis after selecting a detector may take longer while it loads.</span></div>')
        with gr.Column(scale=5, min_width=300, elem_id="report-panel"):
            result_html = gr.HTML(EMPTY_REPORT, elem_id="result-container")
            download_report = gr.DownloadButton("Download report", interactive=False, elem_id="download-report")

    with gr.Accordion("Analysis settings", open=False, elem_id="analysis-settings"):
        threshold_slider = gr.Slider(0, 1, value=DEFAULT_THRESHOLD, step=.01, label="Decision threshold", 
                                    info=f"Validation default: {DEFAULT_THRESHOLD:.6f}. A lower threshold flags more images. Changing it updates the decision without rerunning the model.", elem_id="threshold-slider")

    gr.HTML('<div class="evidence-heading"><div><span class="small-label">The detail behind the decision</span><h2>A few different perspectives.</h2></div><p>Each model looks for a different kind of signal.</p></div>')
    evidence_output = gr.HTML(EMPTY_EVIDENCE, elem_id="evidence-output")

    with gr.Accordion("Explore technical details", open=False, elem_id="technical-details"):
        gr.Markdown("The selected detector's score drives the prediction. Forensic + semantic branches measure different things; an anomaly percentile or face signal is not an AI probability. The two detectors are evaluated separately.")
        with gr.Tabs():
            with gr.Tab("Combined scores"):
                final_score_output = gr.Dataframe(label="Model decisions", interactive=False, wrap=True)
            with gr.Tab("Model evidence"):
                branch_output = gr.Dataframe(label="Signal details", interactive=False, wrap=True)
            with gr.Tab("Fusion features"):
                feature_output = gr.Dataframe(label="Inputs to the fusion model", interactive=False)
            with gr.Tab("Research metrics"):
                gr.Markdown("Recorded capstone results, not a guarantee for new uploads. The held-out generator was excluded from our fine-tuning; upstream pretraining is unknown. Its real and generated subsets use different file formats, so format effects remain a limitation.")
                metrics_output = gr.Dataframe(label="Saved test metrics", interactive=False)
    # Retain the old API's preview output without duplicating the image on screen.
    image_preview = gr.Image(type="pil", interactive=False, visible=False)
    gr.HTML(HOW_IT_WORKS, elem_id="about-sections")

    busy_event = run_button.click(set_busy, outputs=[image_input, run_button, clear_button, threshold_slider, model_choice], queue=False, show_progress="hidden", api_name=False)
    predict_event = busy_event.then(predict, inputs=[image_input, threshold_slider, model_choice],
        outputs=[result_html, image_preview, final_score_output, branch_output, feature_output, metrics_output, result_state],
        api_name="predict", concurrency_limit=1, concurrency_id="model-inference", show_progress_on=[result_html])
    predict_event.then(set_ready, outputs=[image_input, run_button, clear_button, threshold_slider, model_choice], queue=False, show_progress="hidden", api_name=False).then(
        build_details, inputs=[result_state, threshold_slider], outputs=[evidence_output, download_report], show_progress="hidden", api_name=False)
    threshold_slider.change(update_threshold, inputs=[result_state, threshold_slider], outputs=[result_html, final_score_output],
                            api_name="update_threshold", show_progress="hidden").then(build_details, inputs=[result_state, threshold_slider],
                            outputs=[evidence_output, download_report], show_progress="hidden", api_name=False)
    image_input.change(on_image_change, inputs=image_input,
        outputs=[result_html, result_state, evidence_output, download_report, final_score_output, branch_output, feature_output, metrics_output],
        queue=False, show_progress="hidden", api_name=False)
    model_choice.change(on_model_change, inputs=[model_choice, image_input],
        outputs=[threshold_slider, model_description, result_html, result_state, evidence_output, download_report,
                 final_score_output, branch_output, feature_output, metrics_output], queue=False, show_progress="hidden", api_name=False)
    clear_button.click(clear_image, inputs=model_choice, outputs=[image_input, threshold_slider], queue=False, show_progress="hidden", api_name=False)

if __name__ == "__main__":
    load_engine().start_background()
    # Preserve Gradio's original defaults: localhost locally, platform configuration in Spaces.
    demo.queue(max_size=12).launch(
                                  server_port=int(os.getenv("PORT", "7860")), show_error=False,
                                  max_file_size="20mb", ssr_mode=False)
