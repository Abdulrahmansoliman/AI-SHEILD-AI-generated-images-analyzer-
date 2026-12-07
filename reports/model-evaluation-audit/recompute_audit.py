"""Read-only audit of saved scores, identities, validation thresholds and metrics."""
import csv
import hashlib
import json
from fractions import Fraction
from pathlib import Path
import numpy as np

ROOT = Path(__file__).parent
WORKSPACE = ROOT.parents[1]
PACKAGE = WORKSPACE / 'deployment/azure'
REVIEW = ROOT / 'saved_predictions'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def read(path):
    with path.open(encoding='utf-8-sig', newline='') as stream:
        rows = list(csv.DictReader(stream))
    assert len({r['sample_id'] for r in rows}) == len(rows)
    return rows

def arrays(rows, column):
    y = np.array([int(r['label']) for r in rows])
    p = np.array([float(r[column]) for r in rows])
    assert set(y) == {0, 1} and np.isfinite(p).all() and ((0 <= p) & (p <= 1)).all()
    return y, p

def counts(y, p, threshold):
    predicted = p >= threshold
    tp, fp = int(np.sum(predicted & (y == 1))), int(np.sum(predicted & (y == 0)))
    fn, tn = int(np.sum(~predicted & (y == 1))), int(np.sum(~predicted & (y == 0)))
    return tp, fp, fn, tn

def metrics(y, p, threshold):
    tp, fp, fn, tn = counts(y, p, threshold)
    positive, negative = p[y == 1][:, None], p[y == 0][None, :]
    auc = np.mean((positive > negative) + .5 * (positive == negative))
    return dict(n=len(y), threshold=threshold, accuracy=(tp+tn)/len(y),
                auc=float(auc), f1=2*tp/(2*tp+fp+fn), recall=tp/(tp+fn),
                fpr=fp/(fp+tn), tp=tp, fp=fp, fn=fn, tn=tn,
                brier=float(np.mean((p-y)**2)))

def threshold_audit(y, p, selected):
    records = []
    for t in np.unique(np.concatenate(([0.0], p, [1.0]))):
        tp, fp, fn, tn = counts(y, p, t)
        records.append((Fraction(2*tp, 2*tp+fp+fn), float(t)))
    best = max(v for v, _ in records)
    ties = [t for v, t in records if v == best]
    actual = metrics(y, p, selected)['f1']
    return dict(selected=selected, maximum_f1=float(best), selected_f1=actual,
                selection_is_optimal=abs(actual-float(best)) < 1e-12,
                tied_candidate_count=len(ties), lowest_optimal=ties[0], highest_optimal=ties[-1])

config = json.loads((PACKAGE/'assets/cf/detector_config.json').read_text())
cf_manifest = json.loads((ROOT/'cf_experiment_manifest.json').read_text())
full_plan = json.loads((PACKAGE/'assets/adapted/experiment_plan.json').read_text())
cf_thresholds = json.loads((ROOT/'cf_thresholds.json').read_text())
full_selection = json.loads((PACKAGE/'assets/adapted/adapted_full_selection.json').read_text())
full_report = json.loads((PACKAGE/'assets/adapted/final_report.json').read_text())
reference_hashes = json.loads((ROOT/'historical_reference_hashes.json').read_text())
identities = {
    'all_four_split_manifest_hashes_match': cf_manifest['split_csv_sha256'] == full_plan['split_sha256'],
    'cf_validation_predictions_match_freeze_hash': sha(ROOT/'cf_validation.csv') == config['source_sha256']['validation_predictions'],
    'cf_manifest_matches_freeze_hash': sha(ROOT/'cf_experiment_manifest.json') == config['source_sha256']['experiment_manifest'],
    'cf_report_matches_freeze_hash': sha(ROOT/'cf_final_report.json') == config['source_sha256']['final_report'],
    'cf_threshold_file_matches_freeze_hash': sha(ROOT/'cf_thresholds.json') == config['source_sha256']['validation_thresholds'],
}
models = {
    'CF/pretrained': ('prob_fake', cf_thresholds['baseline']['max_f1'], ROOT/'cf_pretrained_validation.csv'),
    'CF/finetuned': ('prob_fake', cf_thresholds['finetuned']['max_f1'], ROOT/'cf_validation.csv'),
    'adapted_full/fusion_prob': ('fusion_prob', full_selection['thresholds']['fusion_prob'], ROOT/'adapted_validation.csv'),
}
validations = {name: read(spec[2]) for name, spec in models.items()}
validation_ids = [{r['sample_id']: int(r['label']) for r in data} for data in validations.values()]
identities['validation_images_and_labels_match'] = all(d == validation_ids[0] for d in validation_ids)
thresholds = {name: threshold_audit(*arrays(validations[name], column), threshold)
              for name, (column, threshold, _) in models.items()}

comparisons, distributions = [], []
for split in ('test', 'unseen_generator'):
    paths = {
        'CF/pretrained': ROOT/f'cf_pretrained_{split}.csv',
        'CF/finetuned': REVIEW/f'finetuned_{split}.csv',
        'adapted_full/fusion_prob': REVIEW/f'adapted_full_{split}_predictions.csv',
    }
    split_path = WORKSPACE/f'reports/deployment-validation/{split}.csv'
    manifest_rows = read(split_path)
    by_id = {r['sample_id']: r for r in manifest_rows}
    identities[split+'_manifest_sha256_matches'] = sha(split_path) == full_plan['split_sha256'][split]
    for name, path in paths.items():
        rows = read(path)
        column, threshold, _ = models[name]
        assert {r['sample_id'] for r in rows} == set(by_id)
        assert all(int(r['label']) == int(by_id[r['sample_id']]['label']) for r in rows)
        identities[name+'/'+split+'_images_and_labels_match'] = True
        if name.startswith('CF/'):
            key = next(k for k in reference_hashes if k.endswith('/'+path.name.replace('cf_', '')))
            identities[name+'/'+split+'_recorded_hash_matches'] = sha(path) == reference_hashes[key]
            assert all(r['local_path'] == by_id[r['sample_id']]['local_path'] for r in rows)
        y, p = arrays(rows, column)
        computed = dict(model=name, split=split, **metrics(y, p, threshold))
        reference = next(r for r in full_report['comparison'] if r['model'] == name and r['split'] == split)
        computed['matches_saved_metrics'] = all(abs(computed[k]-reference[k]) < 1e-12 for k in ('accuracy','auc','f1','recall','fpr','brier','tp','fp','fn','tn'))
        computed['accuracy_at_common_0_5'] = metrics(y, p, .5)['accuracy']
        comparisons.append(computed)
        for label in (0, 1):
            values = p[y == label]
            distributions.append(dict(model=name, split=split, label=label, n=len(values),
                                      exact_zero=int(np.sum(values == 0)),
                                      displayed_as_zero=int(np.sum([format(v,'.1%') == '0.0%' for v in values])),
                                      min=float(values.min()), median=float(np.median(values)), max=float(values.max())))

assert all(identities.values()), identities
assert all(v['selection_is_optimal'] for v in thresholds.values()), thresholds
assert all(r['matches_saved_metrics'] for r in comparisons)
report = dict(identity_checks=identities, threshold_checks=thresholds, metrics=comparisons,
              score_distributions=distributions,
              methodology_difference='CF resolves tied maximum F1 toward the lower threshold; adapted code favors the higher threshold. Candidate tie counts above show whether that matters for this run.',
              calculation_scope='Recomputed saved predictions; this does not rerun every image through the deployed neural networks.')
(ROOT/'evaluation-audit.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
with (ROOT/'comparison-recomputed.csv').open('w',newline='',encoding='utf-8') as stream:
    writer=csv.DictWriter(stream,fieldnames=list(comparisons[0]));writer.writeheader();writer.writerows(comparisons)
print(json.dumps(report,indent=2))
