# Model evaluation and threshold audit

Audit date: 7 December 2026. This preserves the investigation of tiny displayed
scores and the user's report that the decision threshold changes between images.
It does not change deployed thresholds, formatting or inference behavior.

## Reproduce the saved-score audit

From the repository root, with Python and NumPy installed:

```sh
python reports/model-evaluation-audit/recompute_audit.py
```

The input prediction CSVs, split manifests and original JSON records are included.
The script recomputes metrics and validation threshold selection from saved scores;
it does not run thousands of images through the neural networks. Original Colab
paths in CSVs are provenance identifiers and do not need to exist locally.
No image files or large checkpoints are required for this calculation.

| Detector | Threshold | Test accuracy (640) | Held-out accuracy (854) |
|---|---:|---:|---:|
| Original pretrained CF | 0.0006862414302304387 | 80.94% | 83.84% |
| Fine-tuned CF | 0.6339887976646423 | 95.16% | 96.60% |
| Adapted forensic + semantic fusion | 0.36611184909624206 | 82.34% | 83.84% |

The saved metrics, sample identities/labels and split hashes agree. Each detector
uses its own maximum-F1 validation threshold, locked before testing. Both fine-tuned
models have a unique best candidate in this run. Different numerical thresholds
are expected because the models' score distributions differ. Training data usage,
preprocessing and compute are not identical between architectures.

No saved test or held-out prediction is exactly zero. For CF, 115/320 real test
images and 158/427 held-out real images display as `0.0%` when rounded to one decimal
percent. A live reference score of 0.0000190484552 (about 0.00190485%) reproduced this.
That says nothing definitive about the user's particular image, which was not
available as an original upload for the audit.

## Recorded live checks

- `live-score-audit.json`: changing the threshold left the raw score unchanged;
  reference real/generated fixtures had the expected score direction.
- `threshold-flow-audit.json`: replacing an image preserved both the default and
  a manually selected threshold. Clear restored the current model default, as did
  switching models. The reported unexplained change was not reproduced.
- `evaluation-audit.json` and `comparison-recomputed.csv`: complete recomputed
  metrics, identity checks, threshold candidates and rounding counts.

`check_live_scores.py` can repeat the HTTP checks after restoring the four original
JPEG fixtures under `../deployment-validation/fixtures/`; their identities are in
the frozen detector configuration and deployment validation records. It sends those
fixtures to the public app. It is not run by the offline audit command above.

These are historical dataset results and small deployment regression checks.
The held-out real/generated image formats differ, and upstream pretraining exposure
is not fully known. Fresh sources and matched re-encoding are needed for broader
generalization claims. A low score does not establish a camera origin.
