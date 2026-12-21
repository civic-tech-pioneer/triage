"""Regression from the S275 user-sim: Alice's 30-item plan on the real providers (FUNCTIONAL F-ITM-1, TECHNICAL 2, 3)."""
import json, os, shutil, subprocess, tempfile, urllib.error, urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
SPACE = 'alice'
PLAN = '# Plan\n\n' + ''.join(f'## S{100 + i}: task {i}\n\nBody {i}.\n\n' for i in range(29))
# The first level-one heading is the document title since S333 (TECHNICAL 4): 29 items, not 30.
ITEMS = 29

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
        ranking_source = Path(os.environ.get('RANKING_MOD_DIR', ROOT.parent / 'ranking'))
        for name, source in [('triage', ROOT), ('attitudes', ROOT.parent / 'attitudes'), ('rating', ROOT.parent / 'rating'), ('ranking', ranking_source)]:
            copy_mod(source, tmp / name)
        (tmp / 'attitudes/.watane-dev.json').write_text(json.dumps({'local_providers': {'agent': str(mock)}}))
        for name in ['rating', 'ranking']:
            (tmp / name / '.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes')}}))
        # Triage imports deliberation since S289; deliberation imports system-one and the agent.
        for name in ['deliberation', 'system-one']:
            copy_mod(Path(os.environ.get(name.upper().replace('-', '_') + '_MOD_DIR', ROOT.parent / name)), tmp / name)
        (tmp / 'deliberation/.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes'), 'agent': str(mock), 'system-one': str(tmp / 'system-one')}}))
        (tmp / 'triage/.watane-dev.json').write_text(json.dumps({'local_providers': {name: str(tmp / name) for name in ['attitudes', 'rating', 'ranking', 'deliberation']}}))
        out = command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env)
        preview = json.loads(out.splitlines()[-1])['result']
        failures = []
        try:
            warm = {'space': 'warm', 'source': 'warm-up.md', 'markdown': '- Warm up\n', 'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            opened = {}
            for _ in range(5):
                opened = page(preview, 'triage', 'api.open-board', warm)
                if 'ok' in opened:
                    break
                approve_all(preview, 'warm')
            assert 'ok' in opened, opened
            # regress_S275_failed_open_leaves_orphans
            approve_all(preview, 'carol', skip=('local/ranking', 'local/triage#triage.item'))
            small = {'space': 'carol', 'source': 'plan.md', 'markdown': '- Alpha\n- Beta\n- Gamma\n', 'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            first = page(preview, 'triage', 'api.open-board', small)
            assert 'err' in first, first
            approve_all(preview, 'carol')
            board = page(preview, 'triage', 'api.open-board', small)['ok']
            for _ in range(4):
                if page(preview, 'triage', 'api.continue-import', {'board': board}) == {'ok': True}:
                    break
            ratings = page(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'both'}})['ok']['ratings']
            if len(ratings) != 3:
                failures.append(('regress_S275_failed_open_leaves_orphans', len(ratings), 'rated subjects for 3 items'))
            # F2.4: a failed registration must not try to remove its allocated subject.
            approve_all(preview, 'dana', skip=('local/ranking', 'local/triage#triage.item'))
            edited = {'space': 'dana', 'source': 'edited.md', 'markdown': '- Alpha\n', 'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            failed = page(preview, 'triage', 'api.open-board', edited)
            assert 'err' in failed, failed
            approve_all(preview, 'dana')
            changed = page(preview, 'triage', 'api.open-board', {**edited, 'markdown': '- Beta\n'})
            if 'ok' not in changed:
                failures.append(('regress_S275_edited_file_after_failed_open', failed, changed))
            # F-RAT-1: a reused scale left empty by partial grants gets the importance and urgency preset.
            held = {f'local/rating#rating.{kind}' for kind in ['cell', 'dim', 'dimension', 'entry', 'frame', 'include', 'item']}
            partial = {'space': 'erin', 'source': 'partial.md', 'markdown': '- Alpha\n', 'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            for _ in range(4):
                attempt = page(preview, 'triage', 'api.open-board', partial)
                if 'ok' in attempt: break
                for row in page(preview, 'attitudes', 'owner.access', {'space': 'erin'})['ok']:
                    reads = [kind for kind in row['declared-reads'] if kind not in held]
                    page(preview, 'attitudes', 'owner.approve', {'space': 'erin', 'identity': row['identity'], 'reads': reads, 'writes': row['declared-writes']})
            approve_all(preview, 'erin')
            for _ in range(4):
                attempt = page(preview, 'triage', 'api.open-board', partial)
                if 'ok' in attempt: break
                approve_all(preview, 'erin')
            if 'ok' not in attempt:
                failures.append(('regress_S275_partial_grants_keep_preset', attempt))
            else:
                dimensions = page(preview, 'triage', 'api.get', {'board': attempt['ok'], 'lens': {'population': 'both'}})['ok']['dimensions']
                if sorted(d['name'] for d in dimensions) != ['effort', 'importance', 'urgency']:
                    failures.append(('regress_S275_partial_grants_keep_preset', dimensions))
            # regress_S275_open_thirty_items
            approve_all(preview, SPACE)
            opened = page(preview, 'triage', 'api.open-board', {**small, 'space': SPACE, 'source': 'factory/PLAN.md', 'markdown': PLAN})
            if 'ok' not in opened:
                failures.append(('regress_S275_open_thirty_items', opened))
            else:
                for _ in range(30):
                    done = page(preview, 'triage', 'api.continue-import', {'board': opened['ok']})
                    if done == {'ok': True}:
                        break
                    if 'err' in done:
                        failures.append(('regress_S275_open_thirty_items', done))
                        break
                view = page(preview, 'triage', 'api.get', {'board': opened['ok'], 'lens': {'population': 'both'}})
                if 'ok' not in view or len(view['ok']['items']) != ITEMS:
                    failures.append(('regress_S275_open_thirty_items', view))
                else:
                    subjects = [item['subject'] for item in view['ok']['items']]
                    dimension = view['ok']['dimensions'][0]['id']
                    for subject in subjects[:3]:
                        rated = page(preview, 'triage', 'api.rate', {'board': opened['ok'], 'subject': subject, 'dimension': dimension, 'milli': 7000})
                        if 'err' in rated: failures.append(('regress_S275_get_after_use', rated))
                    compared = page(preview, 'triage', 'api.prefer', {'board': opened['ok'], 'a': subjects[0], 'b': subjects[1], 'choice': 'a'})
                    if 'err' in compared: failures.append(('regress_S275_get_after_use', compared))
                    reloaded = page(preview, 'triage', 'api.reload', {'board': opened['ok'], 'markdown': PLAN})
                    if 'err' in reloaded: failures.append(('regress_S275_get_after_use', reloaded))
                    for _ in range(30):
                        reimport = page(preview, 'triage', 'api.continue-import', {'board': opened['ok']})
                        if reimport == {'ok': True}:
                            break
                        if 'err' in reimport:
                            failures.append(('regress_S275_get_after_use_reload_import', reimport))
                            break
                    else:
                        failures.append(('regress_S275_get_after_use_reload_import', reimport))
                    for lens_name in ['people', 'both', 'agents']:
                        after = page(preview, 'triage', 'api.get', {'board': opened['ok'], 'lens': {'population': lens_name}})
                        if 'ok' not in after or len(after['ok']['items']) != ITEMS:
                            failures.append(('regress_S275_get_after_use', lens_name, after))
                        elif after['ok']['population'] != 'people':
                            failures.append(('regress_S275_person_lens_after_rating', after['ok']['population']))
            assert not failures, failures
            print('regress_S275_board: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')], env=env, capture_output=True)

if __name__ == '__main__':
    main()
