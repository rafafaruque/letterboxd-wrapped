"""Single-process, bounded background jobs. Polling returns real progress and a basic preview."""
import logging
import os
import re
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from flask import Flask, jsonify, request
from dotenv import load_dotenv
from main import build_wrapped
from errors import WrappedError, error_payload

load_dotenv()

logging.basicConfig(level=os.getenv("LOG_LEVEL", "INFO"), format="%(levelname)s %(name)s %(message)s")
log = logging.getLogger(__name__)

app = Flask(__name__)
pool = ThreadPoolExecutor(max_workers=2)
lock = threading.Lock()
jobs = {}
JOB_TTL = 3600
JOB_TIMEOUT = 1200

def update(job_id, **values):
    with lock:
        if jobs[job_id]['status'] == 'running':
            jobs[job_id].update(values)

def run(job_id, username, year):
    started = time.monotonic()
    log.info("wrapped_job_start job_id=%s username=%s year=%s tmdb_configured=%s", job_id, username, year, bool(os.getenv("TMDB_API_KEY")))
    try:
        result = build_wrapped(username, os.getenv('TMDB_API_KEY'), year=year,
                               progress=lambda **values: update(job_id, **values))
        update(job_id, result=result, preview=None, status='complete', progress=100, stage='ready')
        log.info('wrapped_job_complete job_id=%s username=%s year=%s watches=%s elapsed_seconds=%.2f', job_id, username, result.get('year'), result.get('stats', {}).get('total_films'), time.monotonic() - started)
    except WrappedError as exc:
        log.warning('wrapped_job_failure job_id=%s code=%s exception_type=%s message=%s', job_id, exc.code, type(exc).__name__, str(exc))
        update(job_id, status='error', error=exc.as_dict(), preview=None)
    except Exception as exc:
        log.error("wrapped_job_failure job_id=%s code=INTERNAL_ERROR exception_type=%s", job_id, type(exc).__name__)
        update(job_id, status='error', error=error_payload('INTERNAL_ERROR', 'We could not assemble your annual. Please try again.'), preview=None)

@app.post('/api/wrapped')
def create_wrapped():
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        return jsonify(error=error_payload('INVALID_REQUEST', 'Send a username and calendar year.')), 400
    username = data.get('username', '')
    year = data.get('year', datetime.now().year)
    if not isinstance(username, str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,40}', username.strip()):
        return jsonify(error=error_payload('INVALID_REQUEST', 'Enter a Letterboxd username using letters, numbers, underscores or hyphens.')), 400
    if type(year) is not int or not 1900 <= year <= datetime.now().year:
        return jsonify(error=error_payload('INVALID_REQUEST', 'Choose a valid calendar year.')), 400
    with lock:
        now = time.time()
        for key in list(jobs):
            if now - jobs[key]['created'] > JOB_TIMEOUT and jobs[key]['status'] == 'running':
                jobs[key].update(status='error', error=error_payload('JOB_TIMEOUT', 'This run took too long. Please retry.'), preview=None)
            if now - jobs[key]['created'] > JOB_TTL and jobs[key]['status'] != 'running':
                del jobs[key]
        if sum(j['status'] == 'running' for j in jobs.values()) >= 2 or len(jobs) >= 100:
            return jsonify(error=error_payload('SERVER_BUSY', 'The developing room is busy. Please try again shortly.')), 503
        job_id = uuid.uuid4().hex
        jobs[job_id] = dict(status='running', stage='reading your diary', progress=None, created=now,
                            message='Opening your public diary', completed=0, total=None)
    pool.submit(run, job_id, username.strip(), year)
    return jsonify(job_id=job_id), 202

@app.get('/api/wrapped/<job_id>/status')
def status(job_id):
    with lock:
        job = jobs.get(job_id)
        if not job:
            return jsonify(error=error_payload('JOB_NOT_FOUND', 'This annual has expired or the server restarted. Please create it again.')), 404
        if time.time() - job['created'] > JOB_TIMEOUT and job['status'] == 'running':
            job.update(status='error', error=error_payload('JOB_TIMEOUT', 'This run took too long. Please retry.'), preview=None)
        return jsonify({k: v for k, v in job.items() if k not in ('created', 'result')})

@app.get('/api/wrapped/<job_id>')
def result(job_id):
    with lock:
        job = jobs.get(job_id)
        if not job:
            return jsonify(error=error_payload('JOB_NOT_FOUND', 'This annual is no longer available. Please create it again.')), 404
        if job['status'] == 'error':
            return jsonify(error=job['error']), 422
        if job['status'] != 'complete':
            return jsonify(error=error_payload('JOB_RUNNING', 'Your annual is still developing.')), 202
        return jsonify(job['result'])

if __name__ == '__main__':
    app.run(port=5000, debug=False)
