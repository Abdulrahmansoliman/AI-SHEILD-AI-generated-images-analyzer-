# AI Shield on Azure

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
docker build --platform linux/amd64 -t ai-shield:models-v2 .
docker run --rm --cpus 2 --memory 4g -p 127.0.0.1:7861:7860 ai-shield:models-v2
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

The current UI rounds scores to one decimal percent. Very small nonzero values
can therefore display as `0.0%`. Uploading a replacement image preserves the
threshold; Clear and model switching restore the selected model's default.
This snapshot preserves that behavior for the ongoing investigation.
