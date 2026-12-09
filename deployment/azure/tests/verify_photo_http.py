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


metadata_enabled = 'photo-information' in ids
records = {}
fixtures = Path(fixture)
for model, threshold in [('community_forensics', .6339887976646423), ('forensic_semantic', .36611184909624206)]:
    for name in ('camera.jpg', 'plain.jpg'):
        path = fixtures / name
        file = upload(path)
        ready = sync('image-upload', 'input', [file, model, None])
        assert value(ready, 'download-report') is None
        if metadata_enabled:
            assert value(ready, 'photo-information') == ''
        first, done = analyze(file, threshold, model)
        assert 'aria-busy="true"' in value(first, 'result-container')
        data = report(done)
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        assert data['upload_sha256'] == digest, 'Gradio changed the original bytes'
        assert data['model_id'] == model
        if metadata_enabled:
            photo = data['photo_information']
            assert photo['original_sha256'] == digest
            assert photo['status'] == ('present' if name == 'camera.jpg' else 'absent')
            assert 'GPS' not in json.dumps(photo)
            html = value(done, 'photo-information')
            assert 'Photo information' in html
            if name == 'camera.jpg':
                assert 'Photo editor' in html and 'XMP editor' in html and 'View details' in html
            else:
                assert 'No camera or editing information was found. This is common with screenshots and images shared through social platforms.' in html
            adjusted = sync('threshold-slider', 'input', [.9, model, file, None])
            assert report(adjusted)['photo_information'] == photo
        records[model + '/' + name] = data
        print('PASS', model, name, data['ai_score'], flush=True)
    changed = sync('model-selector', 'input', ['community_forensics' if model == 'forensic_semantic' else 'forensic_semantic', file, None])
    assert value(changed, 'download-report') is None
    if metadata_enabled:
        assert value(changed, 'photo-information') == ''

# Same image across a model switch; metadata and original hash remain identical.
camera = upload(fixtures / 'camera.jpg')
sync('image-upload', 'input', [camera, 'community_forensics', None])
_, first_done = analyze(camera, .6339887976646423, 'community_forensics')
first_report = report(first_done)
sync('model-selector', 'input', ['forensic_semantic', camera, None])
_, second_done = analyze(camera, .36611184909624206, 'forensic_semantic')
second_report = report(second_done)
if metadata_enabled:
    assert first_report['photo_information'] == second_report['photo_information']
assert first_report['ai_score'] == records['community_forensics/camera.jpg']['ai_score']
assert second_report['ai_score'] == records['forensic_semantic/camera.jpg']['ai_score']
cleared = sync('clear-button', 'click', ['forensic_semantic', None])
assert value(cleared, 'image-upload') is None and value(cleared, 'download-report') is None
if metadata_enabled:
    assert value(cleared, 'photo-information') == ''
result = {'url': url, 'passed': True, 'metadata_enabled': metadata_enabled, 'records': records, 'checks': checks}
Path(output).write_text(json.dumps(result, indent=2))
print('PASS: original uploads, both models, replacement, switching, clearing and downloaded reports', flush=True)


