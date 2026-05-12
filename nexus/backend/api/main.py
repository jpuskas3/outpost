"""
nexus/backend/api/main.py
================================================================================
NEXUS Backend API — FastAPI Async Serverless Functions

Architecture
------------
This backend is intentionally minimal and local-first.  It serves as the
HTTP layer for operations that cannot run purely in the browser:

  • File-system access (data/, logs/, cache/)
  • Python-based lab containers (scraper, datafarm, etc.)
  • Local database operations (SQLite)
  • Subprocess management for shell scripts
  • Webhook receiver for external push events

All routes are prefixed /api/nexus/ and can be proxied through nginx or
served directly during development.  The service is designed to run on
localhost and is NOT intended to be publicly exposed.

Running
-------
  pip install -r requirements.txt
  uvicorn nexus.backend.api.main:app --host 127.0.0.1 --port 8765 --reload

Environment variables
---------------------
  NEXUS_DATA_DIR       Path to data directory (default: ./data)
  NEXUS_LOG_DIR        Path to log directory  (default: ./logs)
  NEXUS_SECRET_KEY     JWT signing secret     (auto-generated if not set)
  NEXUS_ALLOWED_ORIGIN Frontend origin        (default: http://localhost:*)"
"""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import subprocess
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from fastapi import FastAPI, HTTPException, BackgroundTasks, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, StreamingResponse
from pydantic import BaseModel, Field

# ─── Configuration ─────────────────────────────────────────────────────────

DATA_DIR   = Path(os.environ.get('NEXUS_DATA_DIR', './data'))
LOG_DIR    = Path(os.environ.get('NEXUS_LOG_DIR',  './logs'))
SECRET_KEY = os.environ.get('NEXUS_SECRET_KEY', secrets.token_hex(32))

DATA_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)

# ─── App setup ─────────────────────────────────────────────────────────────

app = FastAPI(
    title       = 'NEXUS Backend API',
    description = 'Local-first serverless functions for the Nexus workstation',
    version     = '1.0.0',
    docs_url    = '/api/nexus/docs',
    redoc_url   = '/api/nexus/redoc',
)

app.add_middleware(
    CORSMiddleware,
    allow_origins     = [os.environ.get('NEXUS_ALLOWED_ORIGIN', 'http://localhost:8000')],
    allow_credentials = True,
    allow_methods     = ['*'],
    allow_headers     = ['*'],
)

# ─── Models ────────────────────────────────────────────────────────────────

class ProjectCreate(BaseModel):
    name:        str
    description: Optional[str] = ''
    status:      Optional[str] = 'active'
    color:       Optional[str] = 'cyan'

class TaskCreate(BaseModel):
    title:       str
    description: Optional[str] = ''
    status:      Optional[str] = 'todo'
    project_id:  Optional[str] = None
    tags:        Optional[list[str]] = Field(default_factory=list)
    due_date:    Optional[str] = None

class LabRunRequest(BaseModel):
    container: str
    config:    Optional[dict[str, Any]] = Field(default_factory=dict)

class ScraperRequest(BaseModel):
    url:    str
    depth:  Optional[int]  = 1
    fields: Optional[list[str]] = Field(default_factory=list)

class WebhookEvent(BaseModel):
    source:  str
    event:   str
    payload: dict[str, Any]

# ─── Health ────────────────────────────────────────────────────────────────

@app.get('/api/nexus/health')
async def health():
    """System health check."""
    return {
        'status':    'ok',
        'version':   '1.0.0',
        'timestamp': datetime.now(timezone.utc).isoformat(),
        'data_dir':  str(DATA_DIR),
    }

# ─── Projects (file-system backed) ────────────────────────────────────────

PROJECTS_FILE = DATA_DIR / 'projects.json'

def _load_projects() -> list[dict]:
    if not PROJECTS_FILE.exists():
        return []
    return json.loads(PROJECTS_FILE.read_text())

def _save_projects(projects: list[dict]) -> None:
    PROJECTS_FILE.write_text(json.dumps(projects, indent=2))

@app.get('/api/nexus/projects')
async def list_projects():
    return _load_projects()

@app.post('/api/nexus/projects', status_code=status.HTTP_201_CREATED)
async def create_project(body: ProjectCreate):
    projects = _load_projects()
    project  = {
        'id':          f'proj_{uuid.uuid4().hex[:8]}',
        'name':        body.name,
        'description': body.description,
        'status':      body.status,
        'color':       body.color,
        'created_at':  datetime.now(timezone.utc).isoformat(),
        'updated_at':  datetime.now(timezone.utc).isoformat(),
    }
    projects.append(project)
    _save_projects(projects)
    return project

@app.delete('/api/nexus/projects/{project_id}')
async def delete_project(project_id: str):
    projects = [p for p in _load_projects() if p['id'] != project_id]
    _save_projects(projects)
    return {'ok': True}

# ─── Tasks ─────────────────────────────────────────────────────────────────

TASKS_FILE = DATA_DIR / 'tasks.json'

def _load_tasks() -> list[dict]:
    if not TASKS_FILE.exists():
        return []
    return json.loads(TASKS_FILE.read_text())

def _save_tasks(tasks: list[dict]) -> None:
    TASKS_FILE.write_text(json.dumps(tasks, indent=2))

@app.get('/api/nexus/tasks')
async def list_tasks(project_id: Optional[str] = None):
    tasks = _load_tasks()
    if project_id:
        tasks = [t for t in tasks if t.get('project_id') == project_id]
    return tasks

@app.post('/api/nexus/tasks', status_code=status.HTTP_201_CREATED)
async def create_task(body: TaskCreate):
    tasks = _load_tasks()
    task  = {
        'id':          f'task_{uuid.uuid4().hex[:8]}',
        'title':       body.title,
        'description': body.description,
        'status':      body.status,
        'project_id':  body.project_id,
        'tags':        body.tags,
        'due_date':    body.due_date,
        'created_at':  datetime.now(timezone.utc).isoformat(),
        'updated_at':  datetime.now(timezone.utc).isoformat(),
    }
    tasks.append(task)
    _save_tasks(tasks)
    return task

@app.patch('/api/nexus/tasks/{task_id}')
async def update_task(task_id: str, body: dict):
    tasks = _load_tasks()
    for t in tasks:
        if t['id'] == task_id:
            t.update(body)
            t['updated_at'] = datetime.now(timezone.utc).isoformat()
            break
    else:
        raise HTTPException(status_code=404, detail='Task not found')
    _save_tasks(tasks)
    return {'ok': True}

@app.delete('/api/nexus/tasks/{task_id}')
async def delete_task(task_id: str):
    tasks = [t for t in _load_tasks() if t['id'] != task_id]
    _save_tasks(tasks)
    return {'ok': True}

# ─── Lab container runner ──────────────────────────────────────────────────

# Container → script mapping (extend as needed)
CONTAINER_SCRIPTS: dict[str, str] = {
    'scraper':  './1scripts/scraper.py',
    'deckboss': './ocontainer/DeckBoss/run.py',
    'datafarm': './ocontainer/DataFarm/run.py',
    'zskipper': './ocontainer/ZSkipper/run.py',
    'captain':  './ocontainer/Captain/run.py',
}

running_processes: dict[str, subprocess.Popen] = {}

@app.post('/api/nexus/labs/run')
async def run_lab(body: LabRunRequest, bg: BackgroundTasks):
    if body.container not in CONTAINER_SCRIPTS:
        raise HTTPException(status_code=400, detail=f'Unknown container: {body.container}')

    if body.container in running_processes:
        proc = running_processes[body.container]
        if proc.poll() is None:
            raise HTTPException(status_code=409, detail=f'{body.container} is already running')

    run_id = uuid.uuid4().hex[:8]
    log_file = LOG_DIR / f'{body.container}_{run_id}.log'

    def _run():
        script = CONTAINER_SCRIPTS[body.container]
        env    = {**os.environ, 'NEXUS_RUN_ID': run_id, **{
            k.upper(): str(v) for k, v in body.config.items()
        }}
        try:
            with open(log_file, 'w') as lf:
                proc = subprocess.Popen(
                    [sys.executable, script],
                    stdout=lf, stderr=subprocess.STDOUT,
                    env=env, cwd=Path('.'),
                )
                running_processes[body.container] = proc
                proc.wait()
        except Exception as e:
            log_file.write_text(f'[ERROR] Failed to start: {e}\n')

    bg.add_task(_run)
    return {'run_id': run_id, 'container': body.container, 'log': str(log_file)}

@app.get('/api/nexus/labs/status/{container}')
async def lab_status(container: str):
    proc = running_processes.get(container)
    if not proc:
        return {'container': container, 'status': 'idle'}
    if proc.poll() is None:
        return {'container': container, 'status': 'running', 'pid': proc.pid}
    return {'container': container, 'status': 'done', 'returncode': proc.returncode}

@app.post('/api/nexus/labs/stop/{container}')
async def stop_lab(container: str):
    proc = running_processes.get(container)
    if not proc or proc.poll() is not None:
        return {'ok': True, 'message': 'Not running'}
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
    return {'ok': True}

@app.get('/api/nexus/labs/log/{container}')
async def stream_log(container: str):
    """Server-sent events stream of the latest container log."""
    log_files = sorted(LOG_DIR.glob(f'{container}_*.log'), key=lambda p: p.stat().st_mtime, reverse=True)
    if not log_files:
        raise HTTPException(status_code=404, detail='No log found')

    log_file = log_files[0]

    async def generate():
        with open(log_file) as f:
            while True:
                line = f.readline()
                if line:
                    yield f'data: {json.dumps({"line": line.rstrip()})}\n\n'
                else:
                    proc = running_processes.get(container)
                    if not proc or proc.poll() is not None:
                        yield 'data: {"done": true}\n\n'
                        break
                    await asyncio.sleep(0.25)

    return StreamingResponse(generate(), media_type='text/event-stream')

# ─── Scraper endpoint ──────────────────────────────────────────────────────

@app.post('/api/nexus/scraper/run')
async def run_scraper(body: ScraperRequest, bg: BackgroundTasks):
    """Queue a URL scrape.  Results are written to data/scrape_{id}.json."""
    scrape_id = uuid.uuid4().hex[:8]
    out_file  = DATA_DIR / f'scrape_{scrape_id}.json'

    def _scrape():
        # Stub implementation — wire to scraper.py logic
        import urllib.request
        try:
            with urllib.request.urlopen(body.url, timeout=10) as resp:
                html = resp.read().decode('utf-8', errors='replace')
            out_file.write_text(json.dumps({
                'id':      scrape_id,
                'url':     body.url,
                'length':  len(html),
                'snippet': html[:500],
                'ts':      datetime.now(timezone.utc).isoformat(),
            }, indent=2))
        except Exception as e:
            out_file.write_text(json.dumps({'error': str(e)}))

    bg.add_task(_scrape)
    return {'scrape_id': scrape_id, 'status': 'queued'}

@app.get('/api/nexus/scraper/result/{scrape_id}')
async def scraper_result(scrape_id: str):
    out_file = DATA_DIR / f'scrape_{scrape_id}.json'
    if not out_file.exists():
        raise HTTPException(status_code=404, detail='Result not ready')
    return json.loads(out_file.read_text())

# ─── Webhook receiver ─────────────────────────────────────────────────────

@app.post('/api/nexus/webhook/{source}')
async def receive_webhook(source: str, request: Request, bg: BackgroundTasks):
    """
    Generic webhook receiver.  POST from any external system and the event
    is stored locally and emitted on the bus (via SSE broadcast).
    """
    payload   = await request.json()
    event_id  = uuid.uuid4().hex[:8]
    event_log = DATA_DIR / 'webhook_events.jsonl'

    entry = {
        'id':      event_id,
        'source':  source,
        'payload': payload,
        'ts':      datetime.now(timezone.utc).isoformat(),
    }

    def _persist():
        with open(event_log, 'a') as f:
            f.write(json.dumps(entry) + '\n')

    bg.add_task(_persist)
    return {'ok': True, 'event_id': event_id}

# ─── Serve data files ──────────────────────────────────────────────────────

@app.get('/api/nexus/data')
async def list_data_files():
    files = [
        {'name': f.name, 'size': f.stat().st_size, 'modified': f.stat().st_mtime}
        for f in DATA_DIR.glob('*.json')
    ]
    return sorted(files, key=lambda f: f['modified'], reverse=True)

@app.get('/api/nexus/data/{filename}')
async def get_data_file(filename: str):
    path = DATA_DIR / filename
    if not path.exists() or not path.name.endswith('.json'):
        raise HTTPException(status_code=404)
    return json.loads(path.read_text())

# ─── System info ──────────────────────────────────────────────────────────

@app.get('/api/nexus/system')
async def system_info():
    return {
        'platform':  sys.platform,
        'python':    sys.version,
        'data_dir':  str(DATA_DIR.resolve()),
        'log_dir':   str(LOG_DIR.resolve()),
        'data_files':len(list(DATA_DIR.glob('*.json'))),
        'log_files': len(list(LOG_DIR.glob('*.log'))),
        'uptime':    time.time(),
    }
