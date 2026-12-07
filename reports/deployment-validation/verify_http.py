"""Exercise both public Gradio detectors against the saved research fixtures."""
import csv
import json
from pathlib import Path
import sys
import time
import urllib.request
import uuid

ROOT = Path(__file__).resolve().parent
url = sys.argv[1].rstrip('/')
config = json.loads((ROOT.parents[1] / 'deployment/azure/assets/cf/detector_config.json').read_text())
fixtures = [('community_forensics', config['default_threshold'], Path(r['path']).name,
             r['expected_prob_fake'], r['expected_logit']) for r in config['fixtures']]
fixtures += [('forensic_semantic', 0.36611184909624206, r['filename'], r['score'], None)
             for r in json.loads((ROOT / 'adapted-fixtures.json').read_text())]
fixtures.append(fixtures[0])  # Switch back after releasing the larger model.
cpu_reference='--cpu-reference' in sys.argv
if cpu_reference:
    reference=json.loads((ROOT/'cpu-reference.json').read_text())['checks']
    fixtures=[(c['model'],0.6339887976646423 if c['model']=='community_forensics' else 0.36611184909624206,
               c['file'],c['actual'],None) for c in reference]


def request(endpoint, data=None, headers=None):
    req = urllib.request.Request(url+endpoint, data=data, headers=headers or {})
    return urllib.request.urlopen(req,timeout=650)


def upload(path):
    boundary='shield-'+uuid.uuid4().hex
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{path.name}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode()
          +path.read_bytes()+f'\r\n--{boundary}--\r\n'.encode())
    with request('/gradio_api/upload', body, {'Content-Type':'multipart/form-data; boundary='+boundary}) as r:
        return json.load(r)[0]


checks=[]
for attempt in range(36):
    try:
        with request('/config') as response:
            state=json.load(response)
        if any(c.get('props',{}).get('elem_id')=='model-selector' for c in state['components']):
            break
    except Exception:
        if attempt==35:
            raise
    print('Waiting for test app readiness...',flush=True)
    time.sleep(10)
for model,threshold,name,expected,logit in fixtures:
    start=time.perf_counter()
    uploaded=upload(ROOT/'fixtures'/name)
    body=json.dumps({'data':[{'path':uploaded,'meta':{'_type':'gradio.FileData'}},threshold,model]}).encode()
    with request('/gradio_api/call/predict',body,{'Content-Type':'application/json'}) as r:
        event=json.load(r)['event_id']
    output=None
    with request('/gradio_api/call/predict/'+event) as response:
        for raw in response:
            line=raw.decode().strip()
            if line.startswith('data: '):
                value=json.loads(line[6:])
                if isinstance(value,list):output=value
    if not output or not output[2]['data']:
        raise RuntimeError('No valid prediction returned: '+str(output)[:500])
    table=output[2]
    result=dict(zip(table['headers'],table['data'][0]))
    actual=float(result['AI-generation score'])
    tolerance=1e-5 if cpu_reference else (2e-5 if model=='community_forensics' else 0.001)
    error=abs(actual-expected)
    checks.append({'model':model,'file':name,'actual':actual,'expected':expected,
                   'difference':error,'same_decision':(actual>=threshold)==(expected>=threshold),
                   'seconds':time.perf_counter()-start,'passed':error<=tolerance,
                   'tables':output[2:6]})
    print(json.dumps({k:v for k,v in checks[-1].items() if k!='tables'}),flush=True)
    report_name='cpu-release-verification.json' if cpu_reference else 'http-parity.json'
    (ROOT/report_name).write_text(json.dumps({'url':url,'checks':checks,'passed':all(c['passed'] and c['same_decision'] for c in checks)},indent=2))
assert len(checks)==13
assert all(c['passed'] and c['same_decision'] for c in checks),'Prediction parity failed'
print('PASS: 13 requests, both detectors and switching back',flush=True)
