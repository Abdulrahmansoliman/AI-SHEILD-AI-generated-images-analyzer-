"""Check score direction and threshold independence on the deployed application."""
import json
from pathlib import Path
import time
import urllib.request
import uuid

ROOT=Path(__file__).parent
FIXTURES=ROOT.parent/'deployment-validation/fixtures'
URL='https://ai-shield.blacktree-fcd1fcc5.swedencentral.azurecontainerapps.io'

def request(endpoint,data=None,headers=None):
    return urllib.request.urlopen(urllib.request.Request(URL+endpoint,data=data,headers=headers or {}),timeout=120)

def predict(name,model,threshold):
    start=time.monotonic()
    boundary='audit-'+uuid.uuid4().hex
    body=(f'--{boundary}\r\nContent-Disposition: form-data; name="files"; filename="{name}"\r\nContent-Type: image/jpeg\r\n\r\n'.encode()+(FIXTURES/name).read_bytes()+f'\r\n--{boundary}--\r\n'.encode())
    with request('/gradio_api/upload',body,{'Content-Type':'multipart/form-data; boundary='+boundary}) as r:
        path=json.load(r)[0]
    body=json.dumps({'data':[{'path':path,'meta':{'_type':'gradio.FileData'}},threshold,model]}).encode()
    with request('/gradio_api/call/predict',body,{'Content-Type':'application/json'}) as r:
        event=json.load(r)['event_id']
    result=None
    with request('/gradio_api/call/predict/'+event) as r:
        for line in r:
            if line.startswith(b'data: '):
                value=json.loads(line[6:])
                if isinstance(value,list):result=value
    if not result or not result[2]['data']:raise RuntimeError('No valid prediction')
    values=dict(zip(result[2]['headers'],result[2]['data'][0]))
    return dict(image=name,model=model,threshold=threshold,score=values['AI-generation score'],
                display_zero='>0.0%</strong>' in result[0],decision=values['decision'],
                detector_id=values['detector ID'],seconds=time.monotonic()-start)

checks=[]
cases=[('30f86cc9bf87e615.jpg','community_forensics',.6339887976646423),
       ('30f86cc9bf87e615.jpg','community_forensics',.36611184909624206),
       ('000592_69c80e1d.jpg','community_forensics',.6339887976646423),
       ('4acbf9e942907ccc.jpg','forensic_semantic',.36611184909624206)]
for case in cases:
    item=predict(*case);checks.append(item);print(json.dumps(item),flush=True)
assert checks[0]['score']==checks[1]['score']
assert checks[0]['score']>0 and checks[0]['display_zero'] and checks[1]['display_zero']
assert abs(checks[0]['score']-1.904847158584744e-5)<1e-8
assert abs(checks[2]['score']-.9826924800872804)<2e-5
assert abs(checks[3]['score']-.10156965440625214)<1e-5
(ROOT/'live-score-audit.json').write_text(json.dumps({'url':URL,'checks':checks,'threshold_changes_raw_score':False,'passed':True},indent=2))
print('PASS: unchanged score across thresholds; nonzero low score rounds to 0.0%; AI score direction correct.',flush=True)
