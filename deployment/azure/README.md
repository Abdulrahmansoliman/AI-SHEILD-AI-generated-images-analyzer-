# AI Shield on Azure

**[Open the live two-model app](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io)**

This directory preserves the serving source deployed on 9 December 2026. Choose
Community Forensics (fine-tuned) or the adapted forensic + semantic pipeline in
the upload panel. These are separate detectors; their scores are not averaged.

**Try an example:** select the Portrait or Deep space thumbnail beneath the
uploader, then select **Analyze image**. Both are bundled public-domain photos;
predictions are calculated by the selected detector. See [image sources](examples/SOURCES.txt).

| Detector | Model ID | Validation-selected default threshold |
|---|---|---:|
| Community Forensics, fine-tuned | `community_forensics` | `0.6339887976646423` |
| AI Shield forensic + semantic, adapted | `forensic_semantic` | `0.36611184909624206` |

The live app uses Gradio. Photo information reuses the local provenance module's
EXIF/XMP extraction only. The FastAPI workflow and C2PA verification remain separate.

## Photo information

The expandable section below a successful detection result shows recorded
camera/device, lens, capture date and software fields. Technical photo tags are
behind **View details**. GPS, serial numbers, filesystem paths and arbitrary
metadata histories are excluded from both the page and downloaded JSON report.
Recorded fields can be changed or removed; absent EXIF and software names do not
establish AI generation. Metadata never enters detector inference or scoring.

`photo_information.py` calls `src.ai_shield_provenance.extract_metadata` on the
original Gradio upload path before PIL validation or model prediction. The existing
`original_upload` preprocessing override returns the uploaded file unchanged;
HTTP/browser checks compare its SHA-256 with the detector and metadata reports.
ExifTool is installed in both Docker build paths and has a five-second timeout.
Errors are represented as unavailable information and do not block prediction.
No C2PA call or SDK dependency was added.

Metadata is cached per browser session and original content hash. Detector changes
reuse it; image input events (including re-uploading the same path), examples and
clearing discard it. Revision checks prevent in-flight extraction or inference
from republishing obsolete data. Report staging directories are removed immediately;
Gradio retains ownership of uploads/download copies with the existing hourly cleanup.
The upload limit remains 20 MB.

The photo release extends the verified live `ui-v3.2` image, whose serving files
were matched byte-for-byte to the `website-examples` working copy before editing.
The older Git snapshot did not yet include that release's example buttons.
The release keeps all model assets, inference files and model configuration intact.

Run the metadata checks in the built container (ExifTool required):

```sh
python -m unittest discover -s tests -p 'test_*.py' -v
python tests/verify_photo_http.py http://127.0.0.1:7860 path/to/fixtures results.json
```

The HTTP fixtures directory contains `camera.jpg` (camera fields, `Software=Photo
editor`, `XMP:CreatorTool=XMP editor`) and `plain.jpg` without camera/editing tags.
Compare the returned report records with the same files on the previous release.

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

For this photo-information release, `Dockerfile.ui` extends the exact previous
production image, adds ExifTool, copies the changed UI/state files and metadata
reader, and verifies the unchanged model assets.
It requires access to the project's private Azure registry; the regular
`Dockerfile` remains the route for a complete build from restored assets.
