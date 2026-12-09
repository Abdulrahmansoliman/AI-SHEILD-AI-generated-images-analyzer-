"""Interaction regressions without downloading or changing model weights."""
import copy
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import pandas as pd
from PIL import Image
import ui
from workspace_state import WorkspaceState


def result_fixture(model=app.DEFAULT_MODEL, score=.73):
    info = app.model_info(model)
    return SimpleNamespace(model_id=model, model_name=info['name'], detector_id=info['detector_id'],
        threshold=info['threshold'], final_prob_fake=score, image_size=(64, 48),
        identity={'fixture': True}, upload_sha256='fixture',
        features=pd.DataFrame([{'signal': .73}]),
        branches={'community_forensics': SimpleNamespace(name='Detector', score=score, status='ok')})


class FrontendChecks(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.image = str(Path(self.folder.name) / 'image.png')
        Image.new('RGB', (64, 48)).save(self.image)
        self.workspace = WorkspaceState()
        self.result = result_fixture()

    def fake_engine(self, result=None, action=None):
        def predict(image, model):
            if action:
                action()
            return result or self.result
        return patch.object(app, 'load_engine', return_value=SimpleNamespace(predict=predict))

    def complete(self, threshold=.6):
        with self.fake_engine():
            return list(app.analyze_ui(self.image, threshold, app.DEFAULT_MODEL, self.workspace))[-1]

    def test_analysis_clears_old_report_before_work_and_finishes_atomically(self):
        self.complete()
        with self.fake_engine():
            flow = app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace)
            busy = next(flow)
            self.assertIsNone(self.workspace.result)
            self.assertIn('aria-busy="true"', busy[app.result_html])
            self.assertIsNone(busy[app.download_report]['value'])
            self.assertFalse(busy[app.download_report]['interactive'])
            self.assertTrue(busy[app.final_score_output].empty)
            self.assertFalse(busy[app.run_button]['interactive'])
            done = next(flow)
        self.assertIs(self.workspace.result, self.result)
        self.assertTrue(done[app.run_button]['interactive'])
        report = json.loads(Path(done[app.download_report]['value']).read_text())
        self.assertEqual(report['decision_threshold'], .6)
        self.assertEqual(report['ai_score'], .73)
        self.assertIn('73.00%', done[app.result_html])

    def test_model_switch_preserves_upload_and_clears_all_old_results(self):
        self.complete()
        changed = app.model_changed('forensic_semantic', self.image, self.workspace)
        self.assertNotIn('value', changed[app.image_input])
        self.assertEqual(self.workspace.image, self.image)
        self.assertIsNone(self.workspace.result)
        self.assertEqual(changed[app.threshold_slider]['value'], app.MODELS['forensic_semantic']['threshold'])
        self.assertIsNone(changed[app.download_report]['value'])
        self.assertEqual(changed[app.evidence_output], ui.EMPTY_EVIDENCE)
        for component in (app.final_score_output, app.branch_output, app.feature_output, app.metrics_output):
            self.assertTrue(changed[component].empty)

    def test_clear_and_replacement_do_not_reset_custom_threshold(self):
        self.complete(.9)
        cleared = app.clear_workspace(app.DEFAULT_MODEL, self.workspace)
        self.assertIsNone(cleared[app.image_input]['value'])
        self.assertNotIn('value', cleared[app.threshold_slider])
        changed = app.image_changed(self.image, app.DEFAULT_MODEL, self.workspace)
        self.assertNotIn('value', changed[app.threshold_slider])
        self.assertIn('Ready to analyze', changed[app.result_html])

    def test_threshold_updates_report_and_decision_without_inference(self):
        self.complete()
        with patch.object(app, 'load_engine', side_effect=AssertionError('Must not run inference')):
            changed = app.threshold_changed(.9, app.DEFAULT_MODEL, self.image, self.workspace)
        report = json.loads(Path(changed[app.download_report]['value']).read_text())
        self.assertEqual(report['decision_threshold'], .9)
        self.assertEqual(report['prediction'], 'below_ai_threshold')
        self.assertIn('Below AI threshold', changed[app.result_html])
        self.assertEqual(changed[app.final_score_output].iloc[0]['threshold'], .9)

    def test_reset_restores_only_selected_models_default(self):
        self.complete(.9)
        reset = app.reset_model_threshold(app.DEFAULT_MODEL, self.image, self.workspace)
        expected = app.MODELS[app.DEFAULT_MODEL]['threshold']
        self.assertEqual(reset[app.threshold_slider]['value'], expected)
        report = json.loads(Path(reset[app.download_report]['value']).read_text())
        self.assertEqual(report['decision_threshold'], expected)

    def test_obsolete_inference_cannot_restore_previous_model_result(self):
        def change_during_prediction():
            app.model_changed('forensic_semantic', self.image, self.workspace)
        with self.fake_engine(action=change_during_prediction):
            states = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))
        self.assertEqual(states[-1], {app.result_html: app.gr.skip()})
        self.assertIsNone(self.workspace.result)
        self.assertEqual(self.workspace.model, 'forensic_semantic')

    def test_obsolete_inference_cannot_restore_removed_image(self):
        with self.fake_engine(action=lambda: app.clear_workspace(app.DEFAULT_MODEL, self.workspace)):
            states = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))
        self.assertEqual(states[-1], {app.result_html: app.gr.skip()})
        self.assertIsNone(self.workspace.image)
        self.assertIsNone(self.workspace.result)

    def test_old_threshold_callback_cannot_reattach_previous_model_report(self):
        self.complete()
        app.model_changed('forensic_semantic', self.image, self.workspace)
        changed = app.threshold_changed(.9, app.DEFAULT_MODEL, self.image, self.workspace)
        self.assertEqual(changed, {app.result_html: app.gr.skip()})

    def test_unreadable_upload_clears_old_result_and_recovers_controls(self):
        self.complete()
        invalid = Path(self.folder.name) / 'broken.png'
        invalid.write_text('not an image')
        changed = app.image_changed(str(invalid), app.DEFAULT_MODEL, self.workspace)
        self.assertIn('role="alert"', changed[app.result_html])
        self.assertIsNone(changed[app.download_report]['value'])
        with self.assertLogs('ai_shield.frontend', level='ERROR'):
            done = list(app.analyze_ui(str(invalid), .6, app.DEFAULT_MODEL, self.workspace))[-1]
        self.assertTrue(done[app.image_input]['interactive'])
        self.assertTrue(done[app.run_button]['interactive'])
        self.assertIsNone(self.workspace.result)

    def test_worker_timeout_allows_retry_and_disables_download(self):
        from inference_runtime import InferenceTimeout
        def timeout():
            raise InferenceTimeout()
        with self.fake_engine(action=timeout), self.assertLogs('ai_shield.frontend', level='ERROR'):
            done = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))[-1]
        self.assertTrue(done[app.run_button]['interactive'])
        self.assertIn('worker has been reset', done[app.result_html])
        self.assertIsNone(done[app.download_report]['value'])
        self.assertIsNone(self.workspace.result)
        self.assertTrue(self.complete()[app.download_report]['interactive'])

    def test_report_write_failure_does_not_leave_controls_locked_or_stale_download(self):
        with self.fake_engine(), patch.object(app, 'build_details', side_effect=OSError('disk error')):
            with self.assertLogs('ai_shield.frontend', level='ERROR'):
                done = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))[-1]
        self.assertTrue(done[app.run_button]['interactive'])
        self.assertIsNone(done[app.download_report]['value'])
        self.assertIsNone(self.workspace.result)

    def test_invalid_or_wrong_model_scores_never_display_success(self):
        for value in (float('nan'), float('inf'), -.1, 1.1):
            with self.subTest(value=value):
                result = result_fixture(score=value)
                with self.fake_engine(result), self.assertLogs('ai_shield.frontend', level='ERROR'):
                    done = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))[-1]
                self.assertIsNone(done[app.download_report]['value'])
                self.assertIn('role="alert"', done[app.result_html])
        with self.fake_engine(result_fixture('forensic_semantic')), self.assertLogs('ai_shield.frontend', level='ERROR'):
            done = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))[-1]
        self.assertIsNone(self.workspace.result)

    def test_small_scores_and_precise_model_thresholds_are_visible(self):
        result = result_fixture(score=1.9048455214942805e-5)
        html = ui.summary_html(result, result.threshold)
        self.assertIn('&lt;0.01%', html)
        self.assertIn('63.40%', html)
        self.assertIn('&lt;0.01%', ui.evidence_html(result))
        self.assertEqual(app.report_data(result, result.threshold)['ai_score'], result.final_prob_fake)

    def test_bad_threshold_is_rejected_consistently(self):
        for threshold in (float('nan'), -1, 2, None):
            with self.subTest(threshold=threshold):
                with self.assertRaises(ValueError):
                    app.report_data(self.result, threshold)
                with self.assertRaises(ValueError):
                    app.final_frame(self.result, threshold)
                self.assertIn('role="alert"', ui.summary_html(self.result, threshold))

    def test_sessions_have_independent_results_and_locks(self):
        self.complete()
        other = copy.deepcopy(self.workspace)
        self.assertIsNone(other.result)
        other.invalidate(None, 'forensic_semantic')
        self.assertIs(self.workspace.result, self.result)
        self.assertEqual(self.workspace.model, app.DEFAULT_MODEL)

    def test_api_contract_and_original_file_bytes_preserved(self):
        from gradio.data_classes import ImageData
        original = Path(self.image).read_bytes()
        self.assertEqual(app.original_upload(ImageData(path=self.image)), self.image)
        self.assertEqual(Path(self.image).read_bytes(), original)
        with self.fake_engine():
            output = app.predict(self.image, .6, app.DEFAULT_MODEL, progress=lambda *args, **kwargs: None)
        self.assertEqual(len(output), 7)
        self.assertEqual(output[1], self.image)
        self.assertEqual(output[2].iloc[0]['AI-generation score'], .73)
        deps = app.demo.config['dependencies']
        self.assertTrue(any(dep['api_name'] == 'predict' and len(dep['inputs']) == 3 for dep in deps))

    def test_example_replaces_image_clears_report_and_preserves_threshold(self):
        self.complete(.9)
        path = str(app.SPACE_DIR / 'examples' / 'astronaut.png')
        selected = app.choose_example(path, app.DEFAULT_MODEL, self.workspace)
        self.assertEqual(selected[app.image_input]['value'], path)
        self.assertEqual(self.workspace.image, path)
        self.assertIsNone(self.workspace.result)
        self.assertIsNone(selected[app.download_report]['value'])
        self.assertEqual(selected[app.evidence_output], ui.EMPTY_EVIDENCE)
        self.assertNotIn('value', selected[app.threshold_slider])
        self.assertIn('Ready to analyze', selected[app.result_html])

    def test_example_buttons_lock_during_inference_and_unlock_on_completion(self):
        with self.fake_engine():
            flow = app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace)
            busy = next(flow)
            done = next(flow)
        for button in app.example_buttons:
            self.assertFalse(busy[button]['interactive'])
            self.assertTrue(done[button]['interactive'])

    def test_example_selection_invalidates_an_older_inflight_result(self):
        path = str(app.SPACE_DIR / 'examples' / 'hubble_deep_field.jpg')
        with self.fake_engine(action=lambda: app.choose_example(path, app.DEFAULT_MODEL, self.workspace)):
            states = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))
        self.assertEqual(states[-1], {app.result_html: app.gr.skip()})
        self.assertEqual(self.workspace.image, path)
        self.assertIsNone(self.workspace.result)

    def test_empty_analysis_recovers_and_report_download_is_served(self):
        done = list(app.analyze_ui(None, .6, app.DEFAULT_MODEL, self.workspace))[-1]
        self.assertIn('Choose an image first', done[app.result_html])
        self.assertTrue(done[app.run_button]['interactive'])
        done = self.complete()
        from fastapi.testclient import TestClient
        with TestClient(app.demo.app) as client:
            response = client.get('/gradio_api/file=' + done[app.download_report]['value'])
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['ai_score'], .73)


if __name__ == '__main__':
    unittest.main(verbosity=2)
