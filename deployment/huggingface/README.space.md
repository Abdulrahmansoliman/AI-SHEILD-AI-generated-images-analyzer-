---
title: AI Shield
emoji: 🛡️
colorFrom: blue
colorTo: red
sdk: gradio
sdk_version: 5.49.1
app_file: app.py
pinned: false
license: mit
python_version: 3.11
preload_from_hub:
  - google/vit-base-patch16-224-in21k config.json,preprocessor_config.json,model.safetensors b4569560a39a0f1af58e3ddaf17facf20ab919b0
---

# AI Shield Final Detector

This Space is the deployment demo for the AI Shield final project.

The app runs the frozen model branches from the project:

- Phase 1 forensic evidence: EfficientNet-B0, VAE anomaly score, and face-gated OpenForensics.
- Phase 2 semantic evidence: ViT patch tokens with a custom semantic attention head.
- Phase 3 fusion: a GLM late-fusion model that combines forensic and semantic evidence into one fake probability.

The prediction is probabilistic evidence, not a claim of absolute truth.
