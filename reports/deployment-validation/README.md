# Two-model release verification

These are saved results from the 7 December 2026 release at [https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io](https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io).

| Record | Result and scope |
|---|---|
| `cpu-release-verification.json` | 13 public predictions passed against the captured CPU baseline; both detectors and switching back |
| `cpu-reference.json` | Captured CPU baseline used for release regression checks |
| `http-parity.json` | Strict GPU-score comparison: two adapted-model fixtures failed the 0.001 tolerance; all reference classifications matched |
| `numerical-validation.json` | CPU FP32 versus training-GPU TF32 investigation; production arithmetic unchanged |
| `azure-browser-validation.json` | Upload, model switching, report downloads, dark theme and mobile layout passed on the temporary staging app |

The temporary staging app in the browser record has since been deleted. The final
production release and image digest are recorded in
[azure-deployment.json](../../deployment/azure/azure-deployment.json).
The maximum adapted CPU/GPU score difference was 0.0017341923; replaying 1,494 saved
feature vectors through the fusion model differed by at most 2.67e-15. The strict
GPU comparison is preserved as failed. The later CPU-reference check passed.

## Optional live regression check

Restore the original JPEG fixtures under `fixtures/` using the identities in the
[CF configuration](../../deployment/azure/assets/cf/detector_config.json),
`adapted-fixtures.json` and the saved records. Dataset images are not republished here.
Then run from the repository root:

```sh
python reports/deployment-validation/verify_http.py https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io --cpu-reference
```

The command uploads those fixtures and runs both models, including a switch back.
It uses the live service and may take several minutes after an idle period.
Omitting `--cpu-reference` repeats the stricter GPU comparison, whose two known
adapted-model tolerance failures are expected on this CPU runtime.

`test.csv` and `unseen_generator.csv` are frozen split manifests for the
[offline model audit](../model-evaluation-audit/README.md). Historical Colab paths
record dataset identity; they are not local filesystem requirements.
