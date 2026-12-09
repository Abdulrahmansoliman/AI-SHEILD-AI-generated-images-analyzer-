# AI Shield on Azure

## [Open the live app](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io/)

**Current release: 9 December 2026.** The app now defaults to the improved forensic + semantic pair, with fine-tuned Community Forensics as the other option. It includes readable EXIF information, original metadata fields and the portrait example.

**[Read the current release record](../../docs/CURRENT_RELEASE.md)** for the deployed model versions, current thresholds, checks and image digest.

The serving source and records below are an **earlier snapshot**. Their older custom-model threshold and release digest do not describe the current running app. Rebuilding this snapshot does not reproduce the latest website.

---

## Earlier serving-source snapshot

**[Open the live two-model app](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io)**

This directory preserves the serving source deployed on 7 December 2026. Choose
Community Forensics (fine-tuned) or the adapted forensic + semantic pipeline in
the upload panel. These are separate detectors; their scores are not averaged.

| Detector | Model ID | Validation-selected default threshold |
|---|---|---:|
| Community Forensics, fine-tuned | `community_forensics` | `0.6339887976646423` |
| AI Shield forensic + semantic, adapted | `forensic_semantic` | `0.36611184909624206` |

The live app uses Gradio. The EXIF/C2PA FastAPI backend elsewhere in this
repository is a separate local workflow and is not integrated into this page.

## Restore the model assets

Git contains the source, small JSON configurations, training locks and
[artifact manifest](artifact-manifest.json). It does not contain the new model
weights or serialized calibration/fusion objects. A fresh clone needs these
artifacts before the Docker build can succeed.

1. Restore `assets/cf/best.pt` from the exact fine-tuned checkpoint referenced in
   [detector_config.json](assets/cf/detector_config.json). The original
   [CF experiment folder](https://drive.google.com/drive/folders/1vcrWLqMnctbe9axz0qVeFuY4g72OShpj)
   contains the training artifacts; access may require the project owner's account.
2. Restore `effnet_adapted.pt`, `semantic_adapted.pt`,
   `adapted_full_calibrator.joblib` and `adapted_full_fusion.joblib` under
   `assets/adapted/` from the locked
   [adapted run](https://drive.google.com/drive/folders/1Vl66OZCaYahPjdoSFs0_loxDPXos9fDH).
3. Restore the frozen VAE checkpoint and reference-error NPZ under `assets/vae/`,
   and `dffnetv2B0.h5` under `assets/openforensics/`. Their original artifact paths
   and hashes are recorded in [input_hashes.json](assets/adapted/input_hashes.json).
4. Match every file's relative path and SHA-256 against `artifact-manifest.json`.
   Use only the project's trusted artifacts. `verify_assets.py` checks the frozen
   training identities during the build and before model loading.

The owner also has the complete asset directory in the verified local release
package `outputs/ai-shield-two-models/assets`. Copy that directory here when
working from that package. No automatic download of a different checkpoint occurs.

## Build and run

From this directory, after restoring the assets:

```sh
docker build --platform linux/amd64 -t ai-shield:ui-v3 .
docker run --rm --cpus 2 --memory 4g -p 127.0.0.1:7861:7860 ai-shield:ui-v3
```

Open `http://127.0.0.1:7861`. The image includes its weights and runs offline.
The Dockerfile pins the CPU model runtime and runs as an unprivileged user.

The existing Azure Container App uses external HTTPS ingress to port 7860,
2 CPU / 4 GiB, and 0–1 replicas. Idle scale-to-zero can cause a cold start.
A single worker loads the selected model; switching releases the previous one.
Startup has a 600-second budget and inference a 300-second budget. The queue is
bounded at 12 and runs one prediction at a time. The existing upload limit is 20 MB.

## Release and verification

- [Release record and immutable image/rollback digests](azure-deployment.json)
- [Deployment and numerical notes](DEPLOYMENT.txt)
- [Saved release checks](../../reports/deployment-validation/README.md)
- [Model evaluation and threshold audit](../../reports/model-evaluation-audit/README.md)

All 13 CPU-reference prediction checks passed. The strict comparison against GPU
scores remains recorded as failed for two adapted-model fixtures; the maximum
score difference was 0.0017342. No inference arithmetic was changed to hide that
difference. These fixture checks are not a new accuracy benchmark.

## Interactive analysis flow

The UI-only release keeps the frozen checkpoints, preprocessing and numerical
outputs unchanged. It adds an animated scanning state, result reveal, selected
detector feedback and a full-width evidence card for the single CF signal.
Animations respect the operating system's reduced-motion preference.

- Uploading or removing an image clears its previous result, evidence, tables
  and downloadable report together.
- Switching detectors preserves the image, clears the previous analysis and
  selects that detector's validation threshold. Select **Analyze image** to run it.
- While analysis runs, the image stays visible and the editing controls are
  disabled. Completion publishes the result and download together, then enables
  the controls. Timeout, invalid-image and report-generation failures recover
  to a retryable state. Per-session revisions discard obsolete results.
- Clear and replacement uploads preserve a custom threshold. The explicit
  **Reset to this model's default** button restores the selected model's default.
- Scores display two decimal percent, using `<0.01%` or `>99.99%` near the
  endpoints. JSON reports retain full precision. Thresholds display two decimal
  percent; their underlying values are unchanged.

Run the frontend regression tests with the pinned Gradio dependencies:

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python tests/verify_ui_http.py http://127.0.0.1:7861 path/to/fixture.jpg ui-check.json
```

For a UI-only release, `Dockerfile.ui` extends the exact previous production
image, copies only the four UI/state files and verifies the unchanged assets.
It requires access to the project's private Azure registry; the regular
`Dockerfile` remains the route for a complete build from restored assets.
