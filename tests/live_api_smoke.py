"""Opt-in direct HTTP API check against a running Flask server, with real data."""
import json
import time
from pathlib import Path
import requests

BASE='http://127.0.0.1:5000'

def generate(username, year=None):
    payload={'username':username}
    if year is not None:
        payload['year']=year
    started=time.monotonic()
    response=requests.post(BASE+'/api/wrapped',json=payload,timeout=20)
    assert response.status_code==202,response.text
    job_id=response.json()['job_id']
    stages=[]
    while time.monotonic()-started<120:
        status=requests.get(f'{BASE}/api/wrapped/{job_id}/status',timeout=20).json()
        if status['stage'] not in stages:
            stages.append(status['stage'])
            print('stage:',status['stage'],'progress:',status.get('progress'),flush=True)
        if status['status']=='error':
            return None,status['error'],time.monotonic()-started
        if status['status']=='complete':
            response=requests.get(f'{BASE}/api/wrapped/{job_id}',timeout=20)
            assert response.status_code==200,response.text
            return response.json(),None,time.monotonic()-started
        time.sleep(0.25)
    raise AssertionError('Live job timed out')

if __name__=='__main__':
    result,error,elapsed=generate('rafookie')
    assert error is None,error
    assert result['diary_entries'] > 0,result['diary_entries']
    assert result['year']==2026
    assert result['stats']['total_films'] > 0
    assert result['stats']['highest_rated']
    path=Path('artifacts');path.mkdir(exist_ok=True)
    (path/'live-api-wrapped.json').write_text(json.dumps(result,indent=2))
    print('API_RESULT',json.dumps({'diary_entries':result['diary_entries'],'year':result['year'],
          'watches':result['stats']['total_films'],'matched':result['enrichment']['matched'],'seconds':round(elapsed,2)}),flush=True)
    result,error,elapsed=generate('lbwrapped-nonexistent-8f3c2917',2026)
    assert result is None
    assert error['code']=='PROFILE_NOT_FOUND',error
    print('INVALID_PROFILE',json.dumps(error),flush=True)
    result,error,elapsed=generate('rafookie',2020)
    assert result is None
    assert error['code']=='NO_DIARY_ENTRIES',error
    print('EMPTY_YEAR',json.dumps(error),flush=True)
