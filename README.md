# AI Shield

### [🚀 Open the live app](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io/)

**[Live app](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io/)** · **[Project notes on Notion](https://app.notion.com/p/3d4b28a9701681b08a4ecf17f2c617d5)** · **[Current release](docs/CURRENT_RELEASE.md)**

<p align="center">
  <img src="assets/project/project_header_image.jpg" alt="AI Shield project header" width="760">
</p>

AI Shield is my Computational Sciences capstone. I am building a website that helps people check whether an image looks real or AI-generated, then understand the signals behind the result.

**The app is deployed on Azure with two models.** My custom forensic + semantic model is the first option, and fine-tuned Community Forensics is available for comparison. Deployment is done; I am now working on better data, accuracy and generalization.

## Try it

1. **[Open AI Shield](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io/).**
2. Upload an image or click one of the examples.
3. Choose a detector and click **Analyze image**.
4. Read the **Real** or **AI-generated** prediction, then scroll down for the model signals and photo information.
5. Download the report if you want to keep the result.

The app can go idle to control hosting costs. The first request after inactivity or switching models can take longer.

## What is finished — 9 December 2026

- **Two deployed detectors:** my improved texture + visual-context model, and fine-tuned Community Forensics.
- **Clear results:** a model prediction, AI-generation score and the selected detector's decision threshold.
- **An explanation of my model's signals:** separate texture-analysis and visual-context results below the main score.
- **Readable photo information:** a short interpretation plus explanations of available camera details, timestamps, exposure settings, editing software and file properties. The original EXIF fields are still available in an expandable section.
- **A usable web app:** dark interface, selectable examples, model switching without losing the uploaded image, and downloadable reports. The portrait example replaces the older deep-space image.
- **Verification:** 39 regression tests passed, followed by live checks of both detectors, uploads, switching, thresholds, reports and examples. These check the software; they are not accuracy benchmarks.

Photo metadata is extra context and **does not change the AI score**. Missing EXIF does not mean an image is AI-generated. The result is a model estimate, not proof of origin.

## Models currently on the website

| Detector | What it does | Default threshold |
|---|---|---:|
| **AI Shield · forensic + semantic** — first/default | Combines learned texture patterns with visual context | **40.09%** |
| **Community Forensics · fine-tuned** | A separately fine-tuned image detector for comparison | **63.40%** |

For reproducibility, the custom model is the saved **forensic C + semantic S2** pair. Those are internal experiment names; the website uses plain labels. Each detector keeps its own preprocessing and saved threshold. Their scores are not averaged together.

I tested the older VAE and face-related branches with the improved pair. The full extra-branch combination did not give a clear overall improvement, so those branches are **not included in the currently deployed custom model**.

## Current results

| Model/version | Main-test accuracy (640 images) | GPT Image 2 holdout accuracy (854 images) |
|---|---:|---:|
| Original AI Shield — earlier baseline | 58.28% | 55.04% |
| Earlier adapted full pipeline | 82.34% | 83.84% |
| **Current custom AI Shield** | **86.25%** | **86.07%** |
| **Fine-tuned Community Forensics** | **95.16%** | **96.60%** |

My current model improves on the earlier adapted full pipeline by **3.91 percentage points** on the main test. Community Forensics still performs better on these saved sets. My model is first in the app because it is the main focus of my project, not because it has the highest measured accuracy.

These are saved project evaluations, not a promise of the same accuracy on every upload. GPT Image 2 was excluded from this project's adaptation training, but I cannot infer what was in the pretrained models' original data. The [current release notes](docs/CURRENT_RELEASE.md) distinguish the deployed models from older experiments.

## How it works

```mermaid
flowchart TD
    IMAGE[Original uploaded image] --> SELECT[Selected detector]
    SELECT --> OWN[AI Shield: texture + visual context]
    SELECT --> CF[Fine-tuned Community Forensics]
    OWN --> RESULT[Prediction, score and threshold]
    CF --> RESULT
    IMAGE --> EXIF[Read available photo metadata]
    EXIF --> EXPLAIN[Plain-language interpretation + original fields]
    RESULT --> REPORT[Web result + downloadable report]
    EXPLAIN --> REPORT
```

Training runs in Colab. The website loads saved checkpoints for inference. Semantic attention examines relationships within the image; it does not fact-check an event or verify a caption. C2PA verification exists in the separate local backend and is not part of the current website's EXIF panel.

## What I am improving next

1. **More varied data:** aim for around 5,000 real and 5,000 generated images from different sources. This is the next collection target, not an already completed dataset.
2. **Better splits:** remove duplicates, keep related images together, and reserve fresh sources or generators for a separate final test.
3. **Controlled training:** compare against the saved models, limit trainable parameters where needed, and use early stopping when validation performance stops improving.
4. **Realistic evaluation:** check false positives on real images and test matched JPEG compression and resizing. Extra branches need to earn their added complexity and cost.

**Main data issue:** source and file-format differences can become shortcuts. For example, the held-out set contains real JPEGs and generated PNGs. Fresh-source and matched-format tests are needed before claiming broad generalization.

The current Azure app uses **2 CPU / 4 GiB**, with **zero to one replica**. No extra Azure resources or paid interpretation APIs were added for the latest EXIF update.

**More detail:** [Current release](docs/CURRENT_RELEASE.md) · [Earlier Azure source and setup](deployment/azure/README.md) · [Evaluation audit](reports/model-evaluation-audit/README.md) · [Local backend](docs/BACKEND.md) · [Provenance module](docs/PROVENANCE.md).

## Original Pipeline — Preserved Project History

The following sections document the initial image detector, its datasets, figures and deployment bundle. They remain useful for understanding how the project developed; the latest system status and comparison are above. The original stages were:

- **Phase 1: forensic evidence** from low-level visual artifacts, reconstruction error, and face-specific manipulation cues.
- **Phase 2: semantic evidence** from a ViT-based attention model that looks at how image regions relate to each other.
- **Phase 3: late fusion** with a GLM/logistic-regression meta-layer that combines both layers into one final fake probability.

The important design choice is that the final model is not one giant black-box image model. Each branch produces evidence, then the final GLM learns how much to trust each evidence source.

## Original Pipeline: Visual Overview

<p align="center">
  <img src="assets/project/readme/ai_shield_architecture.svg" alt="AI Shield forensic, semantic, and GLM fusion architecture" width="950">
</p>

This diagram describes the original pipeline. The forensic layer supplies pixel-level and face-level signals; the semantic layer learns relationships between image regions. The GLM combines their features into a classification score. Its sigmoid output is not automatically a calibrated probability.

## Main Links

| Resource | Link |
|---|---|
| **Live Azure app — both fine-tuned detectors** | <https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io> |
| Legacy Hugging Face app — old fusion detector | <https://huggingface.co/spaces/AbdelrahmanSoliman/AI_sheild> |
| GitHub repository | <https://github.com/Abdulrahmansoliman/AI-SHEILD-AI-generated-images-analyzer-> |
| Notion — project progress | <https://app.notion.com/p/3d4b28a9701681b08a4ecf17f2c617d5> |
| Product design — Google Docs | <https://docs.google.com/document/d/1vCUV068RRmIJ_LnPKz_iY6x_YcW1lcw_Dgsa3YBGGRg/edit> |
| Product design — Overleaf | <https://www.overleaf.com/project/6ae0c29e81776eff66a00ba9> |
| Presentation | <https://docs.google.com/presentation/d/1JoESgiaO4YmpZz-RyHJruzWqKdzWtdqI7vRFd77VVNk/edit> |
| Community Forensics implementation | <https://github.com/JeongsooP/Community-Forensics> |
| CF experiment artifacts | <https://drive.google.com/drive/folders/1vcrWLqMnctbe9axz0qVeFuY4g72OShpj> |
| Diagnostic notebooks and outputs | <https://drive.google.com/drive/folders/1_htnscO9Pc_zuFG6WOxgFSXs0NFrHWVw> |
| Tiny-GenImage dataset | <https://huggingface.co/datasets/TheKernel01/Tiny-GenImage> |
| OpenForensics paper/dataset page | <https://openaccess.thecvf.com/content/ICCV2021/html/Le_OpenForensics_Large-Scale_Challenging_Dataset_for_Multi-Face_Forgery_Detection_and_Segmentation_ICCV_2021_paper.html> |
| Original GenImage project | <https://github.com/GenImage-Dataset/GenImage> |

## What the Legacy App Does

Upload an image and the deployed app runs:

1. **EfficientNet-B0 forensic classifier**
   - Broad real/fake image detector trained on Tiny-GenImage.
   - Produces `effnet_logit`, `effnet_prob`, and calibrated `effnet_calibrated_prob`.

2. **Real-only VAE anomaly branch**
   - Learns reconstruction behavior from real images.
   - Produces reconstruction error and reconstruction-error percentile.
   - This is an anomaly score, not a direct fake probability.

3. **Computer-vision face gate**
   - Checks whether a valid face is present.
   - Prevents the face-specific model from being trusted on images where no face exists.

4. **OpenForensics face branch**
   - Face-specific manipulation detector.
   - Only meaningful when the face gate finds a valid face.

5. **Semantic ViT attention branch**
   - Uses a pretrained ViT backbone plus my custom semantic transformer head.
   - The custom head includes multi-head self-attention, attention pooling, and a classifier.
   - Produces semantic fake probability and attention summary features.

6. **Final Phase 3 GLM fusion**
   - Combines forensic and semantic evidence into one final fake probability.
   - Also exposes the Phase 1 forensic-only GLM score so the user can compare the forensic layer against the full system.

### Semantic Attention Head

<p align="center">
  <img src="assets/project/readme/semantic_attention_head.png" alt="Phase 2 semantic branch diagram showing ViT tokens and custom multi-head attention head" width="950">
</p>

The semantic model uses ViT patch tokens and a custom multi-head attention head so patches can interact before classification. The intention was to capture cues beyond local textures, such as inconsistent visual relationships. The architecture alone does not establish that it reliably recognizes strange hands or impossible scenes; it does not perform factual context checking.

## Original Phase 3 Test Results — Historical Benchmark

These are the saved Phase 3 test metrics from the original deployment bundle. Preserve them as results on that experiment's test split, not as current performance on Dataset v1 or arbitrary uploads.

| Model | AUC | Accuracy | Precision | Recall | F1 | Brier | Threshold |
|---|---:|---:|---:|---:|---:|---:|---:|
| EfficientNet calibrated | 0.956 | 0.903 | 0.939 | 0.861 | 0.899 | 0.078 | 0.56 |
| Semantic ViT attention | 0.930 | 0.859 | 0.840 | 0.887 | 0.863 | 0.113 | 0.64 |
| Phase 1 forensic-only GLM | 0.958 | 0.897 | 0.919 | 0.871 | 0.894 | 0.075 | 0.39 |
| Final forensic + semantic GLM | **0.982** | **0.941** | **0.943** | **0.939** | **0.941** | **0.049** | 0.42 |

On this original test split, the full fusion outperformed either branch alone. That supports combining these signals for this experiment; it does not establish why every prediction improved or guarantee the same benefit on new distributions. The newer comparison above shows that CF remains the stronger benchmark, while the custom model is the first option in the current app.

### Fusion Curves

<p align="center">
  <img src="assets/project/readme/fusion_roc_pr_curves.png" alt="Phase 3 fusion ROC and precision recall curves" width="950">
</p>

The red curve is the full forensic + semantic GLM. It gives the strongest ROC-AUC and average precision because it uses both evidence families instead of trusting one branch alone.

### What The GLM Learned

<p align="center">
  <img src="assets/project/readme/glm_coefficients.png" alt="Phase 3 full GLM standardized coefficients" width="760">
</p>

This coefficient plot is why I like the GLM fusion layer. It is not just a black-box average. Positive coefficients push the final decision toward fake, while negative coefficients pull it back toward real after feature scaling. The model learned that both semantic evidence and forensic evidence matter, but not every branch should receive the same weight.

### Runtime Threshold Slider

<p align="center">
  <img src="assets/project/readme/runtime_threshold_demo.svg" alt="Runtime threshold slider explanation" width="900">
</p>

The legacy deployed app includes a threshold slider. Moving it does not retrain or rerun the models. It only changes the cutoff used to convert the score into a Real/Fake label. Its original validation-selected GLM threshold is **42%**; this is different from the earlier adapted pipeline's approximately 36.6%, the current custom model's 40.09%, and CF's 63.40%.

## Dataset Choices

### Tiny-GenImage

Tiny-GenImage was the main supervised real/fake image dataset for the Phase 1 and Phase 2 branches. I intentionally kept the same dataset and split across the forensic and semantic notebooks because the goal was to test whether the semantic layer adds complementary information, not whether a new dataset changes the distribution.

Using the same dataset also makes the final fusion clean: every row in the fusion table can align the forensic evidence and semantic evidence for the same image.

### OpenForensics

OpenForensics was used for the face-specific branch. This was important because many generated or manipulated images include people, and a general image detector is not always enough for face manipulation. The original system used a face gate so the OpenForensics score was used only when a valid face was detected. This branch is not in the current deployed custom pair.

## Repository Map

Current additions to the original layout below:

| Path | Purpose |
|---|---|
| `deployment/azure/` | Earlier two-model serving-source snapshot; see `docs/CURRENT_RELEASE.md` for the running release |
| `deployment/huggingface/` | Redesigned legacy Space frontend and runtime supervision |
| `reports/model-evaluation-audit/` | Reproducible saved-score comparison and threshold investigation |
| `reports/deployment-validation/` | CPU/GPU parity records and public release checks |
| `backend/` | Separate local FastAPI upload, detector and provenance pipeline |
| `src/ai_shield_cf_inference.py` | Frozen CF inference implementation |
| `src/ai_shield_provenance.py` | EXIF extraction and C2PA verification |
| `src/ai_shield_full_adaptation.py` | Original full-pipeline adaptation helpers |
| `src/ai_shield_diagnostics.py` | Branch/fusion diagnostics |
| `docs/BACKEND.md`, `docs/PROVENANCE.md` | Current setup and report contracts |
| `requirements-backend.txt`, `requirements-provenance.txt`, `requirements-adaptation.txt` | Dependencies for separate workflows |
| `tests/` | Backend, provenance, adaptation and diagnostic checks |

```text
deepfake-image-detector/
|-- README.md
|-- DEPLOYMENT.md
|-- requirements.txt
|-- streamlit_app.py
|-- deployment/
|   |-- ai_shield_app.py
|   `-- ai_shield_inference.py
|-- notebooks/
|   |-- phase1_forensic_report.ipynb
|   |-- phase2_semantic_report.ipynb
|   |-- phase3_fusion_report.ipynb
|   `-- make_ai_shield_deployment_bundle_colab.ipynb
|-- reports/
|   |-- assignment.tex
|   `-- legacy/
|-- scripts/
|   `-- extract_notebook_figures.py
|-- src/
|   |-- ai_shield_cache.py
|   |-- ai_shield_drive.py
|   |-- ai_shield_metrics.py
|   `-- ai_shield_plots.py
|-- code/
|   |-- main/
|   |-- PretrainedModel/
|   `-- results/
`-- assets/
    |-- project/
    |   `-- readme/
    `-- legacy_screenshots/
```

## Running the Current Backend Locally

Follow [docs/BACKEND.md](docs/BACKEND.md) for environment setup, ExifTool installation and the exact verified artifacts. Model weights are not included in Git; the unrelated root `best.pt` is **not** the selected CF checkpoint. Keep the current backend environment separate from the legacy TensorFlow/fusion requirements.

After completing that setup, run from the repository root:

```bash
python -m uvicorn backend.app:app --host 127.0.0.1 --port 8000
```

Open `http://127.0.0.1:8000/docs` for the upload form, or send an image to `POST /analyze` using multipart field `file`. The report contains `detection`, `evidence` and timing fields; provenance remains separate from the AI score. See [PROVENANCE.md](docs/PROVENANCE.md) to inspect metadata without running a detector.

## Running the Legacy App Locally

The easiest way to inspect the project is the hosted Hugging Face app:

<https://huggingface.co/spaces/AbdelrahmanSoliman/AI_sheild>

For local inference, the app needs the deployment artifact bundle. The bundle is large, so it is not meant to be edited inside the repo.

```bash
pip install -r requirements.txt
streamlit run streamlit_app.py
```

The local app expects:

```text
ai_shield_deployment_bundle.zip
```

in the repository root. On first run it extracts the bundle into:

```text
deployment_artifacts/
```

Deployment details are in [DEPLOYMENT.md](DEPLOYMENT.md).

## Notebooks

Recent notebooks extend, rather than replace, the original reports:

| Notebook | Purpose |
|---|---|
| [CF freeze](notebooks/AI_Shield_CF_Freeze_v1.ipynb) | Record detector identity and verify saved reference predictions |
| [Full-pipeline fine-tuning](notebooks/AI_Shield_Full_Pipeline_FineTuning_v1.ipynb) | Adapt original branches and refit fusion while retaining frozen auxiliary models |
| [Branch-score audit](notebooks/AI_Shield_01_Branch_Score_Audit_v1.ipynb) | Inspect individual branch scores and errors |
| [Fusion ablations](notebooks/AI_Shield_02_Fusion_Ablations_v1.ipynb) | Test which feature combinations help |
| [Failure review](notebooks/AI_Shield_03_Failure_Review_v1.ipynb) | Review disagreements, errors and potential dataset shortcuts |

The report notebooks are the reproducibility appendices for the project:

| Notebook | Purpose |
|---|---|
| `notebooks/phase1_forensic_report.ipynb` | Forensic layer: EfficientNet, VAE, OpenForensics, face-gated fusion |
| `notebooks/phase2_semantic_report.ipynb` | Semantic layer: ViT tokens, custom multi-head self-attention, semantic cache |
| `notebooks/phase3_fusion_report.ipynb` | Final fusion: merge forensic + semantic outputs, train GLM, evaluate |
| `notebooks/make_ai_shield_deployment_bundle_colab.ipynb` | Collects trained artifacts from Drive into a deployment bundle |

The notebooks are written to be Colab-friendly and artifact-safe. They check Drive for existing checkpoints, cached predictions, CSVs, plots, and metrics before running expensive stages.

## Hand-Built Parts

The project uses pretrained models where that is the correct engineering choice, but several important parts are implemented directly:

- custom branch-output caching and feature-table construction
- face-gated OpenForensics routing logic
- custom semantic transformer head on top of ViT patch tokens
- custom multi-head self-attention block in PyTorch
- late-fusion GLM feature construction and evaluation
- deployment inference wrapper that reproduces the trained pipeline

## Artifact Policy

Large model files and generated bundles should not be casually committed to GitHub. The repository keeps the code, notebooks, report source, and helper scripts. The current demo is hosted on Azure; Hugging Face is a legacy demo. The notebooks describe where the Google Drive artifacts are stored during training.

This matters because the trained checkpoints are large and the notebooks already preserve the training outputs. The repo should stay readable enough for someone to understand the project without downloading hundreds of megabytes first.

## Project Story

This started as a deepfake detector, but the failures of a single classifier made the project more interesting. A real authenticity system needs several kinds of evidence:

- forensic signals for pixel-level artifacts
- semantic signals for whether image regions make sense together
- context signals for whether the content is plausible in the real world
- provenance signals for metadata and source history

The original forensic/semantic fusion remains preserved here. I have now deployed both improved detectors and readable EXIF information on the Azure website. My next focus is more diverse data and stronger evaluation. Claim/caption context checking remains future work.
