"""Presentation-only helpers for the AI Shield Gradio Space."""
from __future__ import annotations

from html import escape
import math


def icon(name: str, size: int = 24) -> str:
    paths = {
        "shield": '<path d="M12 3 4.5 6v5.6c0 4.4 3.2 7.7 7.5 9.4 4.3-1.7 7.5-5 7.5-9.4V6L12 3Z"/><path d="m8.5 11.7 2.3 2.3 4.7-4.7"/>',
        "image": '<rect x="3" y="3" width="18" height="18" rx="4"/><circle cx="8.5" cy="8.5" r="1.5"/><path d="m21 15-5-5L6 21"/>',
        "scan": '<path d="M8 3H5a2 2 0 0 0-2 2v3m13-5h3a2 2 0 0 1 2 2v3M3 16v3a2 2 0 0 0 2 2h3m8 0h3a2 2 0 0 0 2-2v-3M3 12h18"/>',
        "layers": '<path d="m12 3 10 5-10 5L2 8l10-5Zm-9 10 9 5 9-5M3 18l9 5 9-5"/>',
        "arrow": '<path d="M5 12h14m-6-6 6 6-6 6"/>',
        "info": '<circle cx="12" cy="12" r="9"/><path d="M12 11v6m0-10v1"/>',
        "check": '<path d="m5 12 4 4L19 6"/>',
        "warning": '<path d="m12 3 10 18H2L12 3Z"/><path d="M12 9v5m0 3v1"/>',
        "document": '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8l-6-6Z"/><path d="M14 2v6h6M8 13h8m-8 4h5"/>',
    }
    return f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">{paths[name]}</svg>'


NAV = f"""
<a class="skip-link" href="#analysis-workspace">Skip to image analysis</a>
<header class="site-header">
  <a class="brand" href="#" aria-label="AI Shield home"><span class="brand-symbol">{icon('shield', 26)}</span><span>AI Shield</span></a>
  <nav aria-label="Main navigation"><a class="nav-active" href="#analysis-workspace">Analyzer</a><a href="#how-it-works">How it works</a><a href="#research">Research</a></nav>
  <span class="research-badge"><span></span>Research preview</span>
</header>
"""

HERO = """
<section class="hero" aria-labelledby="hero-title">
  <div class="hero-copy">
    <p class="hero-label"><span></span>AI-generated image detection</p>
    <h1 id="hero-title">See what<br>the eye misses.</h1>
    <p class="hero-description">Images can tell a convincing story. Look closer with forensic analysis and visual context.</p>
    <a class="hero-cta" href="#analysis-workspace">Inspect an image <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" aria-hidden="true"><path d="M12 4v16m-6-6 6 6 6-6"/></svg></a>
  </div>
  <figure class="inspection-art" aria-labelledby="illustration-caption">
    <div class="inspection-frame">
      <div class="art-toolbar"><span><i></i> A closer look</span><span>Image / signals</span></div>
      <svg class="terrain-art" viewBox="0 0 500 310" fill="none" aria-hidden="true">
        <defs>
          <linearGradient id="sky-shield" x2="0" y2="1"><stop stop-color="#263b60"/><stop offset="1" stop-color="#101722"/></linearGradient>
          <linearGradient id="mountain-shield" x2="0" y2="1"><stop stop-color="#a3c2ec"/><stop offset="1" stop-color="#273c59"/></linearGradient>
          <linearGradient id="lake-shield" x2="0" y2="1"><stop stop-color="#314d72"/><stop offset="1" stop-color="#131c29"/></linearGradient>
          <linearGradient id="scan-shield"><stop stop-color="#92d9ed" stop-opacity="0"/><stop offset="1" stop-color="#92d9ed" stop-opacity=".22"/></linearGradient>
          <clipPath id="terrain-clip"><rect width="500" height="310" rx="3"/></clipPath>
          <pattern id="signal-grid" width="22" height="22" patternUnits="userSpaceOnUse"><path d="M22 0H0v22" stroke="#9dbfea" stroke-opacity=".12" stroke-width=".6"/></pattern>
        </defs>
        <g clip-path="url(#terrain-clip)">
          <path fill="url(#sky-shield)" d="M0 0h500v310H0z"/>
          <circle cx="120" cy="73" r="30" fill="#c5dcf7" opacity=".76"/>
          <path d="m0 204 60-72 43 29 69-92 87 104 49-66 91 98 53-52 48 55v102H0Z" fill="url(#mountain-shield)"/>
          <path d="m109 150 63-81 47 56-30-14-14 17-12-19-21 35-14-5Zm168-4 31-39 49 53-32-18-11 4-9-17-13 18Z" fill="#d7e8f9" opacity=".7"/>
          <path d="m172 69 87 104-19 33-42-64-20-13 10-18Z" fill="#1d3657" opacity=".65"/>
          <path d="M0 212q85-28 167 0t170-6 163 6v98H0Z" fill="url(#lake-shield)"/>
          <g stroke="#92b7de" stroke-opacity=".3"><path d="M45 236h86m56 0h142m-220 17h180m-111 22h198m-262 17h150"/></g>
          <path d="M0 284q69-39 135-7l66 33H0Zm500-55q-57 28-88 81h88Z" fill="#0b121e"/>
          <path d="M254 0h246v310H254z" fill="#0c1628" opacity=".8"/>
          <path d="M254 0h246v310H254z" fill="url(#signal-grid)"/>
          <g stroke="#a2c5f3" stroke-width=".9" opacity=".7">
            <path d="m254 178 54-71 91 98 53-52 48 55M254 201l54-78 91 98 53-52 48 55M254 221l54-81 91 99 53-54 48 58M254 242l54-85 91 99 53-54 48 61M254 263l54-89 91 99 53-54 48 64M254 284l54-93 91 99 53-54 48 67"/>
            <path d="m308 107-20 203m20-203 12 203m-12-203 43 203m-43-203 74 203m17-105-14 105m14-105 19 105m34-157-12 157m12-157 25 157" opacity=".5"/>
          </g>
          <path d="M205 0h49v310h-49z" fill="url(#scan-shield)"/>
          <path d="M254 0v310" stroke="#a9e6f4" stroke-width="1.2"/>
          <g stroke="#c6dcfc" stroke-width="1.5"><path d="M18 36V18h18m428 0h18v18M18 274v18h18m428 0h18v-18"/></g>
          <g fill="#d7e7ff"><circle cx="308" cy="107" r="3"/><circle cx="399" cy="205" r="3"/><circle cx="452" cy="153" r="3"/></g>
        </g>
      </svg>
      <div class="art-legend"><span>Visible surface</span><span>Underlying patterns</span></div>
    </div>
    <figcaption id="illustration-caption">An illustration of looking deeper. Not a model result.</figcaption>
  </figure>
</section>
"""

UPLOAD_HEADING = f"""<div class="panel-heading"><div><span class="section-marker">{icon('image', 18)}</span><h2>Your image</h2></div><span class="panel-step">Start here</span></div>"""

EMPTY_REPORT = f"""
<section class="analysis-report empty-report" aria-label="Analysis report" aria-live="polite">
  <div class="report-top"><h2>Analysis report</h2><span class="status-pill">Awaiting image</span></div>
  <div class="report-empty-content"><div class="report-orbit"><div class="orbit-ring"></div><div class="orbit-ring orbit-ring-inner"></div><div class="orbit-dot"></div><span class="report-symbol">{icon('shield', 42)}</span></div>
  <h3>A closer look starts here.</h3><p>Add an image, then run the analysis.<br>Your results and evidence will appear here.</p></div>
  <div class="report-bottom">{icon('layers', 16)}<span>Forensic signals + visual context</span></div>
</section>
"""

EMPTY_EVIDENCE = f"""<div class="evidence-empty">{icon('layers', 18)}<p>Every signal adds context. Run an analysis to explore the model evidence.</p></div>"""

HOW_IT_WORKS = f"""
<section id="how-it-works" class="how-section" aria-labelledby="how-title">
  <div class="how-heading"><span class="small-label">A thoughtful second look</span><h2 id="how-title">From pixels to perspective.</h2><p>One image. Two detector choices. A result you can explore.</p></div>
  <div class="steps-grid">
    <article><span class="step-icon">{icon('image', 23)}</span><h3>Bring an image</h3><p>Upload a photo or digital image. The original file gives the model more detail to work with.</p></article>
    <article><span class="step-icon">{icon('scan', 23)}</span><h3>Look beneath the surface</h3><p>Forensic and semantic models examine visual patterns, anomalies, and image context.</p></article>
    <article><span class="step-icon">{icon('document', 23)}</span><h3>Explore the evidence</h3><p>Review your selected detector, inspect its signals, and download the analysis report.</p></article>
  </div>
</section>
<section id="research" class="research-section"><div><span class="small-label">Built with curiosity. Used with care.</span><h2>Evidence, with room for uncertainty.</h2></div><div><p>AI Shield is a capstone research project exploring AI-generated image detection. Choose between fine-tuned Community Forensics and our adapted forensic + semantic pipeline.</p><p>No detector can establish an image’s origin with certainty. Compression, editing, and unfamiliar generators can affect results. Use the analysis alongside the image’s source and context.</p><a class="research-link" href="https://github.com/Abdulrahmansoliman/AI-SHEILD-MINI-CAPSTONE" target="_blank" rel="noopener noreferrer">Explore the project {icon('arrow', 16)}</a></div></section>
<footer class="site-footer"><span class="footer-brand">{icon('shield', 18)} AI Shield</span><span>A clearer picture starts with a closer look.</span><span>Capstone research project</span></footer>
"""


def safe_score(value) -> float | None:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) and 0 <= number <= 1 else None


def score_text(value) -> str:
    """Avoid turning a small nonzero estimate into an apparent certainty."""
    score = safe_score(value)
    if score is None:
        return "Unavailable"
    if 0 < score < .0001:
        return "<0.01%"
    if .9999 < score < 1:
        return ">99.99%"
    return f"{score:.2%}"


def loading_html(model_name: str) -> str:
    return f'''<section class="analysis-report loading-report" aria-label="Analysis in progress" aria-busy="true">
      <div class="report-top"><h2>Analysis report</h2><span class="status-pill working-pill"><span class="working-dot"></span>Analyzing</span></div>
      <div class="report-empty-content" role="status" aria-live="polite">
        <div class="scan-stage" aria-hidden="true"><div class="scan-grid"></div><span class="scan-shield">{icon('shield', 48)}</span><div class="scan-beam"></div><i></i><i></i><i></i><i></i></div>
        <h3>Looking beneath the surface.</h3><p class="loading-detector">{escape(model_name)}</p>
        <p>Your image is being analyzed.<br>The first run after switching detectors can take longer.</p>
      </div>
      <div class="report-bottom">{icon('image', 16)}<span>Your image stays here. Results will appear automatically.</span></div>
    </section>'''


def summary_html(result, decision_threshold: float) -> str:
    score = safe_score(result.final_prob_fake)
    if score is None:
        return error_html("The model returned an invalid score. Please try another image.")
    threshold = safe_score(decision_threshold)
    if threshold is None:
        return error_html("Choose a decision threshold between 0 and 1, then try again.")
    synthetic = score >= threshold
    label = "Likely AI-generated" if synthetic else "Below AI threshold"
    tone = "synthetic" if synthetic else "real"
    description = "This detector found signals associated with AI generation." if synthetic else "This detector's score falls below the selected AI-generation threshold. This does not establish a camera origin."
    return f"""
    <section class="analysis-report complete-report {tone}" aria-live="polite" aria-label="Analysis report">
      <div class="report-top"><h2>Analysis report</h2><span class="status-pill complete-pill">{icon('check', 12)} Complete</span></div>
      <div class="verdict-icon">{icon('scan' if synthetic else 'shield', 27)}</div>
      <p class="selected-detector">{escape(result.model_name)}</p>
      <h3 class="verdict">{label}</h3><p class="verdict-description">{description}</p>
      <div class="score-header"><span>AI-generation score</span><strong>{escape(score_text(score))}</strong></div>
      <div class="score-meter" role="meter" aria-label="AI-generation score" aria-valuemin="0" aria-valuemax="100" aria-valuenow="{score * 100:.8f}" aria-valuetext="{escape(score_text(score))}"><span style="width:{score * 100:.6f}%"></span><i style="left:{threshold * 100:.4f}%" title="Decision threshold: {threshold:.2%}"></i></div>
      <div class="score-scale"><span>Fewer AI signals</span><span>More AI signals</span></div>
      <div class="threshold-caption">Decision threshold <b>{threshold:.2%}</b><span>Adjust in analysis settings</span></div>
      <div class="result-caution">{icon('info', 16)}<p>A model estimate, not proof of origin. Review the evidence and source context.</p></div>
    </section>
    """


def ready_html(image) -> str:
    if image is None:
        return EMPTY_REPORT
    if isinstance(image, (str, bytes)) or hasattr(image, "__fspath__"):
        from PIL import Image
        try:
            with Image.open(image) as source:
                width, height = source.size
        except Exception:
            return error_html("This image could not be read. Please choose another image file.")
    else:
        width, height = image.size
    return EMPTY_REPORT.replace("Awaiting image", "Ready to analyze").replace("A closer look starts here.", "Ready for a closer look.").replace("Add an image, then run the analysis.<br>Your results and evidence will appear here.", f"Your {width:,} × {height:,} image is ready.<br>Select Analyze image to explore the signals.")


def error_html(message: str) -> str:
    return f'<section class="analysis-report error-report" role="alert"><div class="report-top"><h2>Analysis report</h2><span class="status-pill">Needs attention</span></div><div class="verdict-icon">{icon("warning", 28)}</div><h3>Let’s try that again.</h3><p>{escape(message)}</p><div class="result-caution">{icon("info", 16)}<p>Your image stays selected so you can retry.</p></div></section>'


BRANCH_INFO = {
    "community_forensics": ("Community Forensics", "Fine-tuned detector", "AI-generation score", "A single learned detector score. It does not provide the separate forensic and semantic signals shown by the other model."),
    "effnet": ("Texture & patterns", "Forensic classifier", "AI-generation score", "Looks for visual patterns associated with generated images."),
    "vae": ("Image anomalies", "Reconstruction model", "Anomaly percentile", "Measures unusual reconstruction error; this is not an AI probability."),
    "face_gate": ("Face detection", "Applicability check", "Face applicability", "Checks whether the face-specific model can contribute meaningful evidence."),
    "openforensics": ("Facial details", "Face forensic model", "Face model score", "Interpreted only when a valid face is detected."),
    "semantic": ("Visual context", "Semantic attention", "AI-generation score", "Examines higher-level patterns and relationships across image regions."),
}


def evidence_html(result) -> str:
    if result is None:
        return EMPTY_EVIDENCE
    cards = []
    face = result.branches.get("face_gate")
    has_face = bool(face and safe_score(face.score) and safe_score(face.score) > 0)
    for key, branch in result.branches.items():
        name, subtitle, unit, explanation = BRANCH_INFO.get(key, (branch.name, "Model evidence", "Score", "Supporting model signal."))
        score = safe_score(branch.score)
        inactive = key == "openforensics" and not has_face
        display = "Not applied" if inactive else score_text(score)
        width = 0 if score is None or inactive else score * 100
        note = "No valid face detected. The model’s neutral value is not evidence of manipulation." if inactive else explanation
        cards.append(f'<article class="evidence-card"><div class="evidence-card-top"><span class="evidence-glyph">{icon("scan" if key in ("effnet", "semantic") else "layers", 18)}</span><span>{escape(subtitle)}</span></div><h3>{escape(name)}</h3><div class="branch-number {"inactive" if inactive else ""}">{escape(display)}</div><span class="branch-unit">{escape(unit)}</span><div class="branch-meter"><span style="width:{width:.2f}%"></span></div><p>{escape(note)}</p><span class="branch-status">{escape(str(branch.status))}</span></article>')
    return '<div class="evidence-grid' + (' single-evidence' if len(cards) == 1 else '') + '">' + ''.join(cards) + '</div>'
