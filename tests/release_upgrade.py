"""Exercise the published Triage home through provider updates (TECHNICAL 6; F-ITM-2, F-RNK-1)."""

import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proof'))
import S652 as served  # noqa: E402

PROVIDERS = Path(os.environ.get('PROVIDERS_DIR', ROOT.parent))
OLD = {'triage': '21c140caeedee5985238c2e03305e641e73ce5b2',
       'attitudes': '16a2c0de5734a6125f17f0d3cbc0ae8819293ba7',
       'rating': 'a8c3ecf9b7e3885544f2451863fc1735a8c6d8cc',
       'ranking': 'e07e261d3d8f102d8ba77a041c89462bc9260fd0',
       'deliberation': '49a13ac8a606fc9ae808792f756e9979d76d1ecf'}
STACK = ['agentic-harness/mock', 'attitudes', 'rating', 'ranking', 'deliberation',
         'system-one', 'gateway', 'vault', 'triage']
SOURCE = '- First item\n- Second item\n'
SPACE = 'release-upgrade'
LENS = {'population': 'both'}


def command(*args, env=None):
    done = subprocess.run(args, env=env, text=True, capture_output=True, timeout=600)
    if done.returncode:
        raise RuntimeError(f'{args}: {done.stdout[-2000:]} {done.stderr[-2000:]}')
    return done.stdout


def copy_old(name, destination):
    source = ROOT if name == 'triage' else PROVIDERS / name
    present = subprocess.run(['git', '-C', str(source), 'cat-file', '-e',
                              f'{OLD[name]}^{{commit}}'], capture_output=True)
    if present.returncode:
        command('git', '-C', str(source), 'fetch', '--depth', '1', 'origin', OLD[name])
    archive = destination.parent / f'{name}.tar'
    command('git', '-C', str(source), 'archive', '--format=tar', '-o', str(archive), OLD[name])
    destination.mkdir()
    with tarfile.open(archive) as contents:
        contents.extractall(destination, filter='data')
    archive.unlink()


def stage(base):
    """Keep old and new binaries separate; the runner selects one of each per update."""
    paths = {}
    for name in STACK:
        key = 'agent' if name == 'agentic-harness/mock' else name
        source = PROVIDERS / name if key != 'triage' else ROOT
        target = base / key
        shutil.copytree(source, target, ignore=shutil.ignore_patterns(
            '.git', 'target', 'node_modules', '.watane-dev.json', 'logic.wasm'))
        paths[key] = target
        if key in OLD:
            old = base / f'old-{key}'
            copy_old(key, old)
            paths[f'old-{key}'] = old
    for prefix in ('', 'old-'):
        agent = paths['agent']
        deps = {
            'attitudes': {'agent': agent},
            'rating': {'attitudes': paths[prefix + 'attitudes']},
            'ranking': {'attitudes': paths[prefix + 'attitudes']},
            'deliberation': {'attitudes': paths[prefix + 'attitudes'], 'agent': agent,
                             'system-one': paths['system-one']},
            'triage': {name: paths[prefix + name] for name in
                       ('attitudes', 'rating', 'ranking', 'deliberation')} | {'agent': agent},
        }
        for name, providers in deps.items():
            (paths[prefix + name] / '.watane-dev.json').write_text(json.dumps({
                'local_providers': {key: str(path) for key, path in providers.items()}}))
    for name, providers in {'system-one': {'gateway': paths['gateway']},
                            'gateway': {'vault': paths['vault']}}.items():
        (paths[name] / '.watane-dev.json').write_text(json.dumps({
            'local_providers': {key: str(path) for key, path in providers.items()}}))
    return paths


def row(ready, name):
    return next(mod for mod in ready['mods'] if mod['local'] == name)


def approve(ready):
    for item in served.ok(ready, row(ready, 'attitudes'), 'owner.access', {'space': SPACE}):
        served.ok(ready, row(ready, 'attitudes'), 'owner.approve', {
            'space': SPACE, 'identity': item['identity'],
            'reads': item['declared-reads'], 'writes': item['declared-writes']})


def action(ready, mod, name, args):
    for _ in range(5):
        result = served.call(ready, mod, name, args)
        if 'ok' in result:
            return result['ok']
        assert result.get('err') == 'not_granted', (name, result)
        approve(ready)
    raise AssertionError((name, result))


def snapshot(ready, board):
    triage = row(ready, 'triage')
    attitudes = row(ready, 'attitudes')
    view = served.ok(ready, triage, 'api.get', {'board': board, 'lens': LENS})
    keys = ('id', 'source', 'space', 'scale', 'ranking', 'items', 'proposals',
            'dimensions', 'ratings', 'order', 'work', 'rater-profile',
            'comparer-profile', 'population', 'basis', 'import-pending',
            'tested', 'test-issue', 'deliberation-roles')
    access = served.ok(ready, attitudes, 'owner.access', {'space': SPACE})
    roles = served.ok(ready, attitudes, 'api.roles', {'space': SPACE})
    drafts = served.ok(ready, attitudes, 'api.drafts', {'space': SPACE})
    saved_view = {key: view[key] for key in keys}
    # New optional status fields are interface additions; compare what the old item held.
    saved_view['items'] = [{key: value for key, value in item.items()
                            if key not in ('status', 'set-back')} for item in view['items']]
    return {
        'view': saved_view,
        'access': {entry['identity']: {
            'reads': set(entry['approved-reads']), 'writes': set(entry['approved-writes'])}
            for entry in access},
        'roles': {(entry['identity'], entry['name']): {
            'profile': entry['profile'], 'enabled': entry['enabled']}
            for entry in roles},
        'drafts': {entry['id']: (entry['subject'], entry['kind']) for entry in drafts},
    }


def preserved(before, after, name):
    assert after['view'] == before['view'], (name, 'board view changed', before['view'], after['view'])
    for identity, approved in before['access'].items():
        assert identity in after['access'], (name, 'approval identity lost', identity)
        assert approved['reads'] <= after['access'][identity]['reads'], (name, 'approved reads lost', identity)
        assert approved['writes'] <= after['access'][identity]['writes'], (name, 'approved writes lost', identity)
    for identity, role in before['roles'].items():
        assert after['roles'].get(identity) == role, (name, 'enabled role changed', identity)
    for draft, value in before['drafts'].items():
        assert after['drafts'].get(draft) == value, (name, 'pending draft changed', draft)


def run_stage(paths, home, use_old, name, before=None):
    folders = [paths['agent'], *[paths[('old-' if item in use_old else '') + item]
                for item in STACK[1:]]]
    process, ready, mods = served.start('local', home, folders)
    try:
        triage = row(ready, 'triage')
        if name == 'initial':
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': SOURCE,
                    'rater-profile': 'careful', 'comparer-profile': 'careful',
                    'deliberation-roles': []}
            board = action(ready, triage, 'api.open-board', args)
            approve(ready)
            for _ in range(10):
                result = served.call(ready, triage, 'api.continue-import', {'board': board})
                if result.get('ok') is True:
                    break
                assert 'ok' in result, result
            view = served.ok(ready, triage, 'api.get', {'board': board, 'lens': LENS})
            assert len(view['items']) == 2, view
            first, second = [entry['subject'] for entry in view['items']]
            for dimension, milli in [('importance', 8000), ('urgency', 7000), ('effort', 3000)]:
                dim = next(entry['id'] for entry in view['dimensions'] if entry['name'] == dimension)
                action(ready, triage, 'api.rate', {'board': board, 'subject': first,
                                                  'dimension': dim, 'milli': milli})
            action(ready, triage, 'api.prefer', {'board': board, 'a': first,
                                                'b': second, 'choice': 'a'})
            attitudes = row(ready, 'attitudes')
            drafts = served.ok(ready, attitudes, 'api.drafts', {'space': SPACE})
            assert drafts, 'old board made no drafts to confirm'
            action(ready, attitudes, 'owner.confirm', {'space': SPACE, 'decisions': [
                {'id': entry['id'], 'action': 'confirm', 'value': None} for entry in drafts]})
            action(ready, triage, 'api.pin', {'board': board, 'subject': second, 'pinned': True})
            action(ready, triage, 'api.set-lens', {'board': board,
                                                 'lens': {'population': 'people-first', 'basis': 'both'}})
            for role in served.ok(ready, attitudes, 'api.roles', {'space': SPACE}):
                action(ready, attitudes, 'owner.enable-role', {'space': SPACE,
                    'identity': role['identity'], 'name': role['name'], 'enabled': True})
        else:
            boards = served.ok(ready, triage, 'api.list-boards', {})
            assert len(boards) == 1, (name, boards)
            board = boards[0]['id']
        current = snapshot(ready, board)
        assert [item['title'] for item in current['view']['items']] == ['First item', 'Second item']
        if before is not None:
            preserved(before, current, name)
        print(json.dumps({'stage': name, 'board': board,
                          'items': len(current['view']['items']),
                          'drafts': len(current['drafts']), 'roles': len(current['roles'])}), flush=True)
        return current
    finally:
        served.stop(process)


def publisher(paths, home):
    old_folders = [paths['agent'], *[paths[('old-' if item in OLD else '') + item]
                                   for item in STACK[1:]]]
    new_folders = [paths['agent'], *[paths[item] for item in STACK[1:]]]
    args = {'space': SPACE, 'source': 'plan.md', 'markdown': SOURCE,
            'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
    process, ready, _ = served.start('per-mod', home, old_folders)
    try:
        triage = row(ready, 'triage')
        refusal = served.call(ready, triage, 'api.open-board', args)
        for _ in range(5):
            if refusal.get('err') != 'not_granted':
                break
            approve(ready)
            refusal = served.call(ready, triage, 'api.open-board', args)
        assert refusal == {'err': 'kind_not_owned'}, refusal
        assert served.ok(ready, triage, 'api.list-boards', {}) == []
        print(json.dumps({'publisher-old-refusal': refusal['err'], 'boards': 0}), flush=True)
    finally:
        served.stop(process)
    process, ready, _ = served.start('per-mod', home, new_folders)
    try:
        triage = row(ready, 'triage')
        approvals = []
        for _ in range(8):
            result = served.call(ready, triage, 'api.open-board', args)
            if 'ok' in result:
                board = result['ok']
                break
            assert result.get('err') == 'not_granted', result
            pending = served.ok(ready, row(ready, 'attitudes'), 'owner.access', {'space': SPACE})
            approvals.append([entry['identity'] for entry in pending
                              if (set(entry['declared-reads']) - set(entry['approved-reads'])
                                  or set(entry['declared-writes']) - set(entry['approved-writes']))])
            approve(ready)
        else:
            raise AssertionError('published board still refused after approvals')
        approve(ready)
        for _ in range(10):
            done = served.call(ready, triage, 'api.continue-import', {'board': board})
            assert 'ok' in done, done
            if done['ok']:
                break
        before = served.ok(ready, triage, 'api.get', {'board': board, 'lens': LENS})
        assert len(before['items']) == 2, before
        page = ROOT / 'tests/publisher_score.js'
        command('node', str(page), triage['url'], board)
        after = served.ok(ready, triage, 'api.get', {'board': board, 'lens': LENS})
        subject = before['items'][0]['subject']
        assert any(row['subject'] == subject and row['score'] is not None
                   for row in after['ratings']), after['ratings']
        assert any(row['subject'] == subject for row in after['order']), after['order']
        print(json.dumps({'publisher-approvals': approvals, 'publisher-board': board,
                          'page-scored': subject}), flush=True)
    finally:
        served.stop(process)


def main():
    with tempfile.TemporaryDirectory(prefix='triage-release-', dir=ROOT.parent) as folder:
        folder = Path(folder)
        paths = stage(folder)
        runner = PROVIDERS / 'attitudes/runner/target/debug/attitudes-release-runner'
        command('cargo', 'build', '--manifest-path', str(PROVIDERS / 'attitudes/runner/Cargo.toml'), '--locked')
        served.RUNNER = runner
        served.ROOT = ROOT
        build_env = dict(os.environ, CARGO_TARGET_DIR=str(folder / 'cargo-target'))
        for key in ('agent', 'system-one', 'gateway', 'vault', *OLD, *[f'old-{key}' for key in OLD]):
            command('watane-dev', 'test', '--dir', str(paths[key]), env=build_env)
        home = folder / 'home'
        old = set(OLD)
        baseline = run_stage(paths, home, old, 'initial')
        for name in ('attitudes', 'rating', 'ranking', 'deliberation', 'triage'):
            old.remove(name)
            run_stage(paths, home, old, f'after-{name}', baseline)
        publisher(paths, folder / 'publisher-home')
    print('release upgrade: local home survives', flush=True)


if __name__ == '__main__':
    main()
