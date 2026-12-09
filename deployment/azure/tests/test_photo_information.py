"""Metadata isolation, upload preservation, failure and lifecycle regressions."""
import copy
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import app
import photo_information as photo
from src import ai_shield_provenance as provenance
import test_frontend
from test_frontend import result_fixture


class PhotoChecks(unittest.TestCase):
    fake_engine = test_frontend.FrontendChecks.fake_engine
    complete = test_frontend.FrontendChecks.complete

    def setUp(self):
        test_frontend.FrontendChecks.setUp(self)
        self.tagged = Path(self.folder.name) / 'camera.jpg'
        from PIL import Image
        Image.new('RGB', (64, 48), 'green').save(self.tagged)
        subprocess.run(['exiftool', '-overwrite_original', '-Make=Camera maker', '-Model=Camera model',
                        '-LensModel=50mm lens', '-DateTimeOriginal=2024:06:01 12:34:56',
                        '-Software=Photo editor', '-XMP:CreatorTool=XMP editor',
                        '-GPSLatitude=52.5', '-GPSLongitude=13.4', str(self.tagged)], check=True, capture_output=True)
        self.image = str(self.tagged)

    def test_real_exif_xmp_and_report_download_without_gps(self):
        original = self.tagged.read_bytes()
        done = self.complete()
        rendered = done[app.photo_output]
        for value in ('Camera maker', 'Camera model', '50mm lens', '2024:06:01', 'Photo editor', 'XMP editor', 'View details'):
            self.assertIn(value, rendered)
        report = json.loads(Path(done[app.download_report]['value']).read_text())
        self.assertEqual(report['photo_information']['original_sha256'], hashlib.sha256(original).hexdigest())
        self.assertEqual(report['ai_score'], .73)
        self.assertNotIn('GPS', json.dumps(report['photo_information']))
        self.assertEqual(self.tagged.read_bytes(), original)

    def test_metadata_free_image_exact_message(self):
        self.image = str(Path(self.folder.name) / 'image.png')
        done = self.complete()
        self.assertIn(photo.ABSENT, done[app.photo_output])
        report = json.loads(Path(done[app.download_report]['value']).read_text())
        self.assertEqual(report['photo_information']['status'], 'absent')

    def test_cache_survives_detector_and_threshold_changes(self):
        with patch.object(photo, 'extract_metadata', wraps=photo.extract_metadata) as extract:
            self.complete()
            changed = app.model_changed('forensic_semantic', self.image, self.workspace)
            self.assertEqual(changed[app.photo_output], '')
            with self.fake_engine(result_fixture('forensic_semantic')):
                done = list(app.analyze_ui(self.image, .4, 'forensic_semantic', self.workspace))[-1]
            self.assertIn('Camera maker', done[app.photo_output])
            threshold = app.threshold_changed(.8, 'forensic_semantic', self.image, self.workspace)
            report = json.loads(Path(threshold[app.download_report]['value']).read_text())
            self.assertEqual(report['photo_information'], self.workspace.photo)
            self.assertEqual(extract.call_count, 1)

    def test_replace_clear_and_session_isolation(self):
        self.complete()
        self.assertIsNone(copy.deepcopy(self.workspace).photo)
        changed = app.image_changed(self.image, app.DEFAULT_MODEL, self.workspace)
        self.assertEqual(changed[app.photo_output], '')
        self.assertIsNone(self.workspace.photo)
        self.complete()
        cleared = app.clear_workspace(app.DEFAULT_MODEL, self.workspace)
        self.assertEqual(cleared[app.photo_output], '')
        self.assertIsNone(self.workspace.photo)

    def test_changed_bytes_at_same_path_are_not_reused(self):
        self.complete()
        from PIL import Image
        Image.new('RGB', (64, 48)).save(self.image)
        done = self.complete()
        self.assertIn(photo.ABSENT, done[app.photo_output])
        self.assertNotIn('Camera maker', done[app.photo_output])

    def test_failure_does_not_change_successful_prediction(self):
        failures = [subprocess.TimeoutExpired('exiftool', 5), OSError('private/path'), ValueError('bad json')]
        for failure in failures:
            with self.subTest(failure=failure):
                app.image_changed(self.image, app.DEFAULT_MODEL, self.workspace)
                with patch.object(photo, 'extract_metadata', side_effect=failure):
                    done = self.complete()
                self.assertIn(photo.UNAVAILABLE, done[app.photo_output])
                self.assertNotIn('private/path', done[app.photo_output])
                report = json.loads(Path(done[app.download_report]['value']).read_text())
                self.assertEqual(report['ai_score'], .73)
                self.assertEqual(report['photo_information']['status'], 'unavailable')
                threshold = app.threshold_changed(.8, app.DEFAULT_MODEL, self.image, self.workspace)
                self.assertEqual(json.loads(Path(threshold[app.download_report]['value']).read_text())['photo_information'], report['photo_information'])

    def test_real_extractor_timeout_and_invalid_json(self):
        for outcome in [subprocess.TimeoutExpired('tool', 5), subprocess.CompletedProcess([], 0, 'not json', '')]:
            kwargs = {'side_effect': outcome} if isinstance(outcome, Exception) else {'return_value': outcome}
            with patch.object(provenance.subprocess, 'run', **kwargs):
                self.assertEqual(provenance.extract_metadata(self.tagged, exiftool='tool', timeout_seconds=5)['status'], 'error')

    def test_actual_subprocess_timeout_and_missing_executable(self):
        tool = Path(self.folder.name) / 'slow-exiftool'
        tool.write_text('#!/bin/sh\nexec sleep 10\n')
        tool.chmod(0o755)
        import time
        started = time.monotonic()
        self.assertEqual(provenance.extract_metadata(self.tagged, exiftool=str(tool), timeout_seconds=.05)['status'], 'error')
        self.assertLess(time.monotonic() - started, 2)
        self.assertEqual(provenance.extract_metadata(self.tagged, exiftool='/missing/exiftool')['status'], 'error')

    def test_extraction_precedes_inference_and_never_calls_c2pa(self):
        events = []
        def extract(path, **kwargs):
            events.append('metadata')
            self.assertEqual(Path(path).read_bytes(), self.tagged.read_bytes())
            self.assertEqual(kwargs, {'include_gps': False, 'timeout_seconds': 5})
            return {'status': 'absent', 'raw_tags': {}}
        with patch.object(photo, 'extract_metadata', side_effect=extract), \
             patch.object(provenance, 'verify_c2pa', side_effect=AssertionError('C2PA must not run')), \
             self.fake_engine(action=lambda: events.append('prediction')):
            list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))
        self.assertEqual(events, ['metadata', 'prediction'])

    def test_stale_extraction_cannot_publish_or_cache(self):
        def extract(*args, **kwargs):
            app.clear_workspace(app.DEFAULT_MODEL, self.workspace)
            return {'status': 'present', 'raw_tags': {'IFD0:Make': 'stale'}}
        with patch.object(photo, 'extract_metadata', side_effect=extract), \
             patch.object(app, 'load_engine', side_effect=AssertionError('Obsolete work must stop')):
            states = list(app.analyze_ui(self.image, .6, app.DEFAULT_MODEL, self.workspace))
        self.assertEqual(states[-1], {app.result_html: app.gr.skip()})
        self.assertIsNone(self.workspace.photo)

    def test_untrusted_fields_escaped_and_bounded(self):
        data = photo.public_photo({'status': 'present', 'raw_tags': {
            'IFD0:Make': '<img src=x onerror=alert(1)>', 'XMP:CreatorTool': '<script>evil</script>',
            'GPS:GPSLatitude': 52.5, 'XMP:History': {'GPS': 12}, 'System:FileName': 'private/path',
            'IFD0:Model': 'a' * 2000, 'IFD0:SerialNumber': 'secret',
            'IPTC:DateCreated': 'not-exif-xmp', 'ExifIFD:LensModel': 'N/A',
        }})
        html = photo.photo_html(data)
        self.assertNotIn('<script>', html)
        self.assertNotIn('<img ', html)
        self.assertIn('&lt;script&gt;', html)
        self.assertNotIn('GPS', json.dumps(data))
        self.assertNotIn('private/path', json.dumps(data))
        self.assertNotIn('secret', json.dumps(data))
        self.assertNotIn('not-exif-xmp', json.dumps(data))
        self.assertNotIn('Lens', data['fields'])
        self.assertEqual(len(data['details']['IFD0:Model']), 1000)

    def test_report_staging_files_are_cleaned_up(self):
        folders = []
        original = tempfile.TemporaryDirectory
        def temporary(*args, **kwargs):
            result = original(*args, **kwargs)
            folders.append(Path(result.name))
            return result
        with patch.object(app.tempfile, 'TemporaryDirectory', side_effect=temporary):
            self.complete()
        self.assertTrue(folders)
        self.assertTrue(all(not p.exists() for p in folders))


if __name__ == '__main__':
    unittest.main()
