"""Read release evidence from Relate and summarize it for the dashboard."""

import json
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
STORE = ROOT / 'data' / 'releases.rl'
ROW_LIMIT = 1000


def binary():
    executable = os.environ.get('RELATE_BIN') or shutil.which('relate')
    if executable:
        return executable
    local = Path.home() / '.local' / 'bin' / 'relate'
    if local.is_file():
        return str(local)
    raise RuntimeError('Relate CLI is missing. See the installation steps in README.md.')


def call_relate(*args, script=None):
    proc = subprocess.run(
        [binary(), 'query', *map(str, args)],
        input=script if script is not None else '',
        capture_output=True, text=True, timeout=15, check=False,
    )
    if proc.returncode:
        details = proc.stderr.strip() or proc.stdout.strip()
        raise RuntimeError(f'Relate exited with code {proc.returncode}: {details}')
    return proc.stdout


def seed_store(path):
    """Build in a temporary path and publish only a complete store."""
    path = Path(path).resolve()
    if path.suffix != '.rl':
        raise ValueError('The seed target must have a .rl extension.')
    path.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=path.parent) as temp:
        staged = Path(temp) / 'seed.rl'
        script = (ROOT / 'data' / 'seed.cypher').read_text(encoding='utf-8')
        call_relate('--database', staged, '--mode', 'envelope', script=script)
        # A concurrent invocation or an existing user store must not be overwritten.
        os.link(staged, path)


def graph_rows(store):
    query = (ROOT / 'queries' / 'comparison.cypher').read_text(encoding='utf-8')
    payload = json.loads(call_relate(
        '--database', store, '--read-only', '--mode', 'envelope',
        '--max-rows', ROW_LIMIT, query,
    ))
    if payload['truncated'] or len(payload['rows']) >= ROW_LIMIT:
        raise RuntimeError('The graph result reached the demo limit. Narrow the comparison.')
    return payload['rows']


def summarize_workflow(workflow):
    for test in workflow['tests'].values():
        test['current'] = test['runs'][0] if test['runs'] else None
        test['status'] = test['current']['outcome'] if test['current'] else 'missing'
    tests = list(workflow['tests'].values())
    statuses = {test['status'] for test in tests}
    if 'failed' in statuses:
        status = 'failed'
    elif tests and statuses == {'passed'}:
        status = 'passed'
    else:
        status = 'missing'
    return {**workflow, 'tests': tests, 'status': status}


def compare_candidates(store=STORE):
    candidates = {}
    for row in graph_rows(store):
        cid = row['candidate_id']
        candidate = candidates.setdefault(cid, {
            'id': cid, 'title': row['title'], 'revision': row['revision'],
            'endpoints': {}, 'workflows': {},
        })
        if row['endpoint_id']:
            candidate['endpoints'][row['endpoint_id']] = row['route']
        if not row['workflow_id']:
            continue
        workflow = candidate['workflows'].setdefault(row['workflow_id'], {
            'id': row['workflow_id'], 'name': row['workflow'], 'routes': [], 'tests': {},
        })
        if row['route'] not in workflow['routes']:
            workflow['routes'].append(row['route'])
        if not row['test_id']:
            continue
        test = workflow['tests'].setdefault(row['test_id'], {
            'id': row['test_id'], 'name': row['test'], 'runs': [], 'earlier': None,
        })
        if not row['run_id']:
            continue
        run = {'id': row['run_id'], 'outcome': row['outcome'],
               'attempt': row['attempt'], 'candidate': row['run_candidate']}
        if run['candidate'] == cid:
            if run not in test['runs']:
                test['runs'].append(run)
        elif row['run_sequence'] is not None and row['run_sequence'] < row['sequence']:
            if test['earlier'] is None:
                test['earlier'] = run

    result = []
    for candidate in candidates.values():
        workflows = [summarize_workflow(w) for w in candidate['workflows'].values()]
        result.append({
            **candidate,
            'endpoints': list(candidate['endpoints'].values()),
            'workflows': workflows,
            'passed': sum(w['status'] == 'passed' for w in workflows),
        })
    return result
