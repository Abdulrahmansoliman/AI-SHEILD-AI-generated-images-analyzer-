"""Exercise Gradio's real session/queue serialization, not just Python callbacks.

Usage: python verify_ui_http.py URL FIXTURE_IMAGE OUTPUT_JSON
"""
import hashlib
import json
from pathlib import Path
import sys
import time
import urllib.request
import uuid

url, fixture, output = sys.argv[1:4]
url = url.rstrip('/')
session = uuid.uuid4().hex
checks = []


def request(endpoint, data=None, headers=None):
    return urllib.request.urlopen(urllib.request.Request(url + endpoint, data=data, headers=headers or {}), timeout=650)


def post(endpoint, data):
    with request(endpoint, json.dumps(data).encode(), {'Content-Type': 'application/json'}) as response:
        return json.load(response)


def upload(path):
    boundary = 'shield-' + uuid.uuid4().hex
    body = (f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{path.name}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode()
            + path.read_bytes() + f'\r\n--{boundary}--\r\n'.encode())
    with request('/gradio_api/upload', body, {'Content-Type': 'multipart/form-data; boundary=' + boundary}) as response:
        return {'path': json.load(response)[0], 'meta': {'_type': 'gradio.FileData'}}


with request('/config') as response:
    config = json.load(response)
ids = {c['props']['elem_id']: c['id'] for c in config['components'] if c.get('props', {}).get('elem_id')}
deps = config['dependencies']


def dependency(element, event):
    return next(d for d in deps if [ids[element], event] in d['targets'])


def decode(dep, data):
    return dict(zip(dep['outputs'], data))


def sync(element, event, data):
    dep = dependency(element, event)
    response = post('/gradio_api/run/predict', {'fn_index': dep['id'], 'data': data, 'session_hash': session})
    return decode(dep, response['data'])


def analyze(file, threshold, model):
    dep = dependency('analyze-button', 'click')
    job = post('/gradio_api/queue/join', {'fn_index': dep['id'], 'data': [file, threshold, model, None], 'session_hash': session})
    first = None
    started = time.monotonic()
    with request('/gradio_api/queue/data?session_hash=' + session) as response:
        for raw in response:
            if not raw.startswith(b'data: '):
                continue
            message = json.loads(raw[6:])
            if message.get('event_id') != job['event_id']:
                continue
            if message['msg'] == 'process_generating' and first is None:
                first = decode(dep, message['output']['data'])
            if message['msg'] == 'process_completed':
                assert message['success'], message
                done = decode(dep, message['output']['data'])
                checks.append({'check': 'queued_analysis', 'model': model, 'seconds': round(time.monotonic()-started, 3)})
                return first, done
    raise AssertionError('Analysis stream ended without completion')


def value(result, element):
    item = result[ids[element]]
    return item.get('value') if isinstance(item, dict) else item


def report(result):
    data = value(result, 'download-report')
    with urllib.request.urlopen(data['url'], timeout=30) as response:
        return json.load(response)


file = upload(Path(fixture))
ready = sync('image-upload', 'input', [file, 'community_forensics', None])
assert 'Ready to analyze' in value(ready, 'result-container')
first, done = analyze(file, .6339887976646423, 'community_forensics')
assert first is not None, 'No loading frame was streamed'
assert 'aria-busy="true"' in value(first, 'result-container')
assert first[ids['analyze-button']]['interactive'] is False
assert value(first, 'download-report') is None
assert first[ids['example-portrait']]['interactive'] is False
assert first[ids['example-space']]['interactive'] is False
assert done[ids['analyze-button']]['interactive'] is True
assert 'complete-report' in value(done, 'result-container')
initial = report(done)
assert initial['model_id'] == 'community_forensics'
checks.append({'check': 'loading_and_completion', 'passed': True, 'score': initial['ai_score']})

changed = sync('threshold-slider', 'input', [.9, 'community_forensics', file, None])
assert report(changed)['decision_threshold'] == .9
cleared = sync('clear-button', 'click', ['community_forensics', None])
assert value(cleared, 'image-upload') is None
assert 'value' not in cleared[ids['threshold-slider']]
assert value(cleared, 'download-report') is None
checks.append({'check': 'threshold_report_and_clear_preserves_custom_setting', 'passed': True})

sync('image-upload', 'input', [file, 'community_forensics', None])
switched = sync('model-selector', 'input', ['forensic_semantic', file, None])
assert 'value' not in switched[ids['image-upload']]
assert value(switched, 'threshold-slider') == .36611184909624206
assert value(switched, 'download-report') is None
assert 'Ready to analyze' in value(switched, 'result-container')
first, done = analyze(file, .36611184909624206, 'forensic_semantic')
full = report(done)
assert full['model_id'] == 'forensic_semantic'
assert full['decision_threshold'] == .36611184909624206
assert full['upload_sha256'] == initial['upload_sha256']
checks.append({'check': 'switch_preserves_image_and_uses_correct_model', 'passed': True, 'score': full['ai_score']})

switched = sync('model-selector', 'input', ['community_forensics', file, None])
assert value(switched, 'threshold-slider') == .6339887976646423
first, done = analyze(file, .6339887976646423, 'community_forensics')
assert report(done)['ai_score'] == initial['ai_score']
checks.append({'check': 'switch_back_reproducible', 'passed': True})

for example in ('example-portrait', 'example-space'):
    selected = sync(example, 'click', ['community_forensics', None])
    assert value(selected, 'download-report') is None
    assert 'Ready to analyze' in value(selected, 'result-container')
    sample = value(selected, 'image-upload')
    with urllib.request.urlopen(sample['url'], timeout=30) as response:
        sample_bytes = response.read()
        assert response.status == 200 and len(sample_bytes) > 10000
    filename = 'astronaut.png' if example == 'example-portrait' else 'hubble_deep_field.jpg'
    expected_hash = hashlib.sha256((Path(__file__).resolve().parents[1] / 'examples' / filename).read_bytes()).hexdigest()
    assert hashlib.sha256(sample_bytes).hexdigest() == expected_hash, 'Example bytes changed'
    assert 'value' not in selected[ids['threshold-slider']]
    checks.append({'check': example + '_served_and_clears_previous_result', 'passed': True})
    if example == 'example-portrait':
        _, example_done = analyze(sample, .6339887976646423, 'community_forensics')
        example_report = report(example_done)
        assert example_report['upload_sha256'] == expected_hash
        assert example_report['model_id'] == 'community_forensics'
        assert example_report['decision_threshold'] == .6339887976646423
        checks.append({'check': 'example_uses_real_analysis_and_original_bytes', 'passed': True})

result = {'url': url, 'passed': True, 'checks': checks}
Path(output).write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2), flush=True)
