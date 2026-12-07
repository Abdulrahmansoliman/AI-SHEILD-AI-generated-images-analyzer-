from pathlib import Path
p = Path(__file__).with_name('main.tex')
s = p.read_text(encoding='utf-8')
changes = {
 'Concept and research goal': 'Product goals and design choices',
 r'\textbf{Can limited additional training, combined with complementary approaches, deliver strong accuracy at manageable cost?} The project tests whether visual forensics, learned visual relationships, recorded provenance and later context checks can reduce dependence on repeatedly training on many generators.': r'\textbf{Build a useful image-checking product with strong accuracy and manageable training and running costs.} Reuse pretrained detectors and combine complementary approaches where they help: visual forensics, learned visual relationships, recorded provenance and later context checks. The aim is to reduce repeated training on large collections of generator outputs.',
 r'This is a research hypothesis. Combining signals is useful only when evaluation shows a benefit. Pretrained models already inherit substantial training data and compute; efficiency claims concern my \emph{additional adaptation and serving cost}, not training the entire system from scratch.': r'Tests guide which components belong in the product. Less training data does not yet mean equal coverage of unfamiliar generators. Pretrained models inherit substantial data and compute; the efficiency target concerns \emph{additional adaptation and serving cost}.',
 'Machine-learning evidence and next tests': 'Model choices and product validation',
 r'\labelled{Data and protocol.}': r'\labelled{Training data and checks.}',
 'I adapted the open-source CF model': r'I adapted the open-source CF model (\href{https://github.com/JeongsooP/Community-Forensics}{Park et al., CVPR 2025})',
 'Training and three diagnostic notebooks have completed.': r'Training and three diagnostic notebooks have completed (\href{https://colab.research.google.com/drive/1jN1QXPyuoh-aKnrrofEYc1kLQW2aYAaz}{AI Shield training notebook}).',
 'real photographs from Open Images and generated images from multiple generators in Qwen-Image-Bench.': r'real photographs from \href{https://storage.googleapis.com/openimages/web/download_v7.html}{Open Images V7} and generated images from multiple generators in \href{https://huggingface.co/datasets/Qwen/Qwen-Image-Bench}{Qwen-Image-Bench} (dataset documentation).',
 'Accuracy on the project benchmarks.': r'Accuracy on the project benchmarks (\href{https://drive.google.com/file/d/1DQ0WQXJqa-irn8wZ0pbbtfVkcJqs4LMP/view}{AI Shield run report}).',
 'What the diagnostics show.': 'Why CF remains primary.',
 'Important limitation.': 'Checks before release.',
 'Existing test results are exploratory evidence, not a fresh final confirmation.': 'Existing tests helped guide development; use fresh images for the final release check.',
 'ExifTool reads camera, software and date records; C2PA checks signed credentials and their validation/trust status.': r'ExifTool reads camera, software and date records (\href{https://github.com/exiftool/exiftool}{ExifTool documentation}); C2PA checks signed credentials and validation/trust status (\href{https://spec.c2pa.org/specifications/specifications/2.3/specs/C2PA_Specification.html}{C2PA specification, sections 14--15}).',
 "Hive is a commercial reference, not a benchmark already beaten. AI Shield's contribution is a reproducible adaptation study and a clear evidence-based interface. No matched Hive evaluation establishes equal accuracy or lower total cost. CF itself inherits broad pretraining; combining approaches cannot yet be claimed to replace it.": r'Hive offers AI-image and deepfake detection (\href{https://docs.thehive.ai/docs/ai-image-and-video-detection}{Hive documentation}). AI Shield focuses on a smaller, practical product: adapted detectors, clear results and separate supporting evidence. Matching Hive with less additional training is a longer-term goal, not a demonstrated result. CF already inherits broad pretraining.',
 r'\textbf{Project evidence:}': r'\textbf{Project links:}',
}
for a,b in changes.items():
 if a not in s: raise ValueError('Missing text: '+a)
 s=s.replace(a,b)
p.write_text(s,encoding='utf-8')
