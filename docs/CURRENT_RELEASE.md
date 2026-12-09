# Current AI Shield release

**Updated: 9 December 2026**

## [Open the live app](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io/)

[Project notes on Notion](https://app.notion.com/p/3d4b28a9701681b08a4ecf17f2c617d5) · [Project overview](../README.md)

I have deployed the improved custom model alongside fine-tuned Community Forensics. The website is ready to use; the next phase is improving the models with more varied data and stronger evaluation.

## What is deployed

| Website option | Saved version | Default threshold |
|---|---|---:|
| AI Shield · forensic + semantic — first/default | Forensic C + semantic S2, with saved calibration and fusion | `0.4008616088524291` |
| Community Forensics · fine-tuned | `cf_finetune_v1_max_f1` | `0.6339887976646423` |

The models run separately. Each uses its own preprocessing and threshold. VAE and face-related auxiliary branches are not included in the current custom model. Their experimental results did not justify replacing the deployed pair with the full extra-branch combination.

| Saved evaluation | Custom AI Shield | Fine-tuned Community Forensics |
|---|---:|---:|
| Main test — 640 images | 86.25% | 95.16% |
| GPT Image 2 holdout — 854 images | 86.07% | 96.60% |

These are saved project-set results. They are not a fresh independent evaluation of arbitrary uploads. Source/format differences remain a known limitation.

## Latest website changes

- Real / AI-generated result labels, clearly presented as model predictions.
- Plain-language texture and visual-context explanations instead of experiment names.
- A visible Photo information & EXIF panel with short interpretation, grouped field explanations and expandable original values.
- Camera/lens, dates, exposure settings, editing software and file properties shown when available.
- The user's supplied portrait replaces the deep-space example without changing the image bytes.
- Downloadable reports retain the recorded metadata and include readable field explanations.

EXIF comes from the original upload and never enters model scoring. Missing metadata and editing-software names do not prove AI generation. The website does not display precise location or device serial numbers. C2PA verification remains a separate local-backend feature.

## Checks completed

**39 regression tests passed.** Checks covered threshold/classification agreement, EXIF formatting, unsafe metadata text, missing metadata, failures, upload replacement, model switching, stale results and report downloads.

The public Azure app was then checked with real queued inference using both detectors. Switching retained the original upload, cleared the old result and selected the correct model threshold. Both examples were served with their original bytes; the portrait was also analyzed. Desktop and mobile metadata layouts were reviewed.

The latest UI image preserves all 22 underlying production image layers, including the model assets, and adds two UI/example layers. This release does not change model weights, preprocessing, fusion or thresholds.

## Deployment record

- Platform: existing Azure Container App `ai-shield`, Sweden Central.
- Resources: 2 CPU / 4 GiB, minimum 0 / maximum 1 replica; HTTP scaling concurrency 10.
- Live image tag: `exif-reader-20261209`.
- Live image digest: `sha256:bfde79cabc47658df8cf8421e08497dd5e9d4da8977fe3c3ccf2f68c634515e9`.
- Previous model-release digest: `sha256:9217d3968d82f23cd8648d40c5964a65642f3382a66a0320edef064a344bf070`.
- No additional Azure resources or external interpretation services were provisioned for this update.

Scale-to-zero can mean a slower first request. The app is not guaranteed to stay warm, and these resource limits do not make hosting permanently free.

The existing files in `deployment/azure/` document an earlier serving-source snapshot. This page records the newer running release; do not assume rebuilding the older snapshot reproduces the current site. The original model history and older deployment instructions are retained for reference.
