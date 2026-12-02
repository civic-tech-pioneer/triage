"""Regression from the S275 user-sim: Alice's 30-item plan on the real providers (FUNCTIONAL F-ITM-1, TECHNICAL 2, 3)."""
import json, os, shutil, subprocess, tempfile, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SPACE = 'alice'
PLAN = '# Plan\n\n' + ''.join(f'## S{100 + i}: task {i}\n\nBody {i}.\n\n' for i in range(29))

def command(*args, cwd=None, env=None):
    p = subprocess.run(args, cwd=cwd, env=env, text=True, capture_output=True)
    if p.returncode:
        raise RuntimeError(f'{args}:\n{p.stdout}\n{p.stderr}')
    return p.stdout

def copy_mod(source, dest):
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns('.git', 'target', 'node_modules', '.watane-dev.json', 'logic.wasm'))

def page(preview, package, name, args):
    port = preview['api'].split(':')[2].split('/')[0]
    url = next(p['url'] for p in preview['pages'] if urlparse(p['url']).hostname.split('.')[0] == package)
    request = urllib.request.Request('http://localhost:' + port + '/call', json.dumps({'fn': name, 'args': args}).encode(),
        headers={'Host': urlparse(url).netloc, 'Origin': url.rstrip('/'), 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(request))['value']
    except urllib.error.HTTPError as error:
        return {'err': error.read().decode()}

def approve_all(preview, space, skip=(None, None)):
    for row in page(preview, 'attitudes', 'owner.access', {'space': space})['ok']:
        reads = [kind for kind in row['declared-reads'] if (row['identity'], kind) != skip]
        page(preview, 'attitudes', 'owner.approve', {'space': space, 'identity': row['identity'], 'reads': reads, 'writes': row['declared-writes']})

def main():
    mock = Path(os.environ['AGENT_MOCK_DIR']).resolve()
    with tempfile.TemporaryDirectory(prefix='triage-s275-') as tmp:
        tmp = Path(tmp)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        for name, source in [('triage', ROOT), ('attitudes', ROOT.parent / 'attitudes'), ('rating', ROOT.parent / 'rating'), ('ranking', ROOT.parent / 'ranking')]:
            copy_mod(source, tmp / name)
        (tmp / 'attitudes/.watane-dev.json').write_text(json.dumps({'local_providers': {'agent': str(mock)}}))
        for name in ['rating', 'ranking']:
            (tmp / name / '.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes')}}))
        (tmp / 'triage/.watane-dev.json').write_text(json.dumps({'local_providers': {name: str(tmp / name) for name in ['attitudes', 'rating', 'ranking']}}))
        out = command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env)
        preview = json.loads(out.splitlines()[-1])['result']
        failures = []
        try:
            warm = {'space': 'warm', 'source': 'warm-up.md', 'markdown': '# Warm up\n', 'rater-profile': None, 'comparer-profile': None}
            opened = {}
            for _ in range(5):
                opened = page(preview, 'triage', 'api.open-board', warm)
                if 'ok' in opened:
                    break
                approve_all(preview, 'warm')
            assert 'ok' in opened, opened
            # regress_S275_failed_open_leaves_orphans
            approve_all(preview, 'carol', skip=('local/ranking', 'local/triage#triage.item'))
            small = {'space': 'carol', 'source': 'plan.md', 'markdown': '- Alpha\n- Beta\n- Gamma\n', 'rater-profile': None, 'comparer-profile': None}
            first = page(preview, 'triage', 'api.open-board', small)
            assert 'err' in first, first
            approve_all(preview, 'carol')
            board = page(preview, 'triage', 'api.open-board', small)['ok']
            ratings = page(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'both'}})['ok']['ratings']
            if len(ratings) != 3:
                failures.append(('regress_S275_failed_open_leaves_orphans', len(ratings), 'rated subjects for 3 items'))
            # regress_S275_open_thirty_items
            approve_all(preview, SPACE)
            opened = page(preview, 'triage', 'api.open-board', {**small, 'space': SPACE, 'source': 'factory/PLAN.md', 'markdown': PLAN})
            if 'ok' not in opened:
                failures.append(('regress_S275_open_thirty_items', opened))
            else:
                view = page(preview, 'triage', 'api.get', {'board': opened['ok'], 'lens': {'population': 'both'}})
                if 'ok' not in view or len(view['ok']['items']) != 30:
                    failures.append(('regress_S275_open_thirty_items', view))
            assert not failures, failures
            print('regress_S275_board: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')], env=env, capture_output=True)

if __name__ == '__main__':
    main()
