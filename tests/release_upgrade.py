"""Exercise the published Triage home through provider updates (TECHNICAL 6; F-ITM-2, F-RNK-1)."""

import json
import os
import shutil
import subprocess
import sys
import tarfile
import tempfile
from contextlib import nullcontext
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
OLD_HOME_RUNNER = 'ecc913babd9f26dbe29023e5ac63f54ca7ef3682'
STACK = ['agentic-harness/mock', 'attitudes', 'rating', 'ranking', 'deliberation',
         'system-one', 'gateway', 'vault', 'triage']
TITLES = ('First item', 'Second item', 'Third item', 'Fourth item', 'Fifth item', 'Sixth item')
SOURCE = ''.join(f'- {title}\n' for title in TITLES)
SPACE = 'release-upgrade'
LENS = {'population': 'both'}
RANK_LENS = {'voices': [], 'basis': 'both', 'weights': []}
RANK_KINDS = ('local/ranking#ranking.prior', 'local/ranking#ranking.prefer',
              'local/ranking#ranking.pin')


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
    kinds = sorted({kind for entry in access for kind in
                    entry['declared-reads'] + entry['declared-writes']})
    history = served.ok(ready, attitudes, 'api.history', {
        'space': SPACE, 'kinds': kinds, 'subjects': None})
    saved_view = {key: view[key] for key in keys}
    # New optional status fields are interface additions; compare what the old item held.
    saved_view['items'] = [{key: value for key, value in item.items()
                            if key not in ('status', 'set-back')} for item in view['items']]
    return {
        'view': saved_view,
        'access': {entry['identity']: {
            'reads': set(entry['approved-reads']), 'writes': set(entry['approved-writes'])}
            for entry in access},
        'roles': {(entry['identity'], entry['name']): entry for entry in roles},
        'drafts': {entry['id']: (entry['subject'], entry['kind']) for entry in drafts},
        'history': {entry['attitude']['id']: entry for entry in history},
    }


def ranking_evidence(ready, view):
    """Record every Ranking row and its C1 kind, including drafts and withdrawn history."""
    ranking = row(ready, 'ranking')
    attitudes = row(ready, 'attitudes')
    inspected = served.ok(ready, ranking, 'api.inspect', {
        'ranking': view['ranking'], 'target': view['ranking'], 'lens': RANK_LENS})
    history = served.ok(ready, attitudes, 'api.history', {
        'space': SPACE, 'kinds': list(RANK_KINDS), 'subjects': None})
    kinds = {entry['attitude']['id']: entry['attitude']['kind'] for entry in history}
    titles = {item['subject']: item['title'] for item in view['items']}
    subjects = {}
    for subject in {entry['subject'] for entry in inspected}:
        record = served.ok(ready, attitudes, 'api.get', {'id': subject})
        subjects[subject] = [titles[ref] for ref in record['refs'] if ref in titles]
    rows = [{**entry, 'kind': kinds[entry['id']], 'items': subjects[entry['subject']]}
            for entry in inspected]
    return sorted(rows, key=lambda entry: (entry['subject'], entry['kind'], entry['id']))


def row_identity(entry):
    return (entry['id'], entry['author'], entry['voice'], entry['subject'], entry['kind'],
            tuple(entry['value']), entry['basis'], entry['state'], entry['source'], entry['seq'])


def prove_first_open(ready, before, after, triage_voice, scored):
    assert not any(entry['voice'].startswith('agent:') and entry['state'] == 'stated'
                   for entry in before), (
        'people lens would exclude a pre-existing counted agent row too', before)
    previous = {entry['id']: entry for entry in before}
    current = {entry['id']: entry for entry in after}
    assert previous.keys() <= current.keys(), ('ranking statement disappeared', before, after)
    assert all(row_identity(current[key]) == row_identity(entry)
               for key, entry in previous.items()), ('ranking statement changed', before, after)
    added = [entry for key, entry in current.items() if key not in previous]
    priors = [entry for entry in added if entry['kind'].endswith('ranking.prior')]
    assert len(priors) == len(scored) and len(added) == len(priors), ('unexpected first-open writes', added)
    attitudes = row(ready, 'attitudes')
    prior_items = {served.ok(ready, attitudes, 'api.get', {'id': entry['subject']})['refs'][-1]
                   for entry in priors}
    assert prior_items == set(scored), (prior_items, scored, priors)
    assert all(entry['voice'] == triage_voice and entry['author'] == 'self'
               and entry['state'] == 'stated'
               and 'rating scores@1' in entry['source']
               and json.loads(bytes(entry['value']).decode())['source'] == entry['source']
               for entry in priors), priors  # F-TOP-4: only sourced triage priors are new.
    print(json.dumps({'ranking-first-open-before': before, 'ranking-first-open-after': after}), flush=True)
    return priors


def prove_order(ready, before, after):
    """The new agent rows alone explain every score and place change."""
    ranking = row(ready, 'ranking')
    ranking_id = after['view']['ranking']
    old = before['view']['order']
    current = after['view']['order']
    without_new_agent_rows = served.ok(ready, ranking, 'api.order', {
        'ranking': ranking_id, 'lens': {**RANK_LENS, 'voices': ['people']}})
    compact = lambda rows: [(entry['subject'], entry['score-milli'], entry['comparisons'])
                            for entry in rows]
    assert compact(without_new_agent_rows) == compact(old), (
        'without triage agent rows, old scores and order differ', old, without_new_agent_rows)
    assert compact(served.ok(ready, ranking, 'api.order', {
        'ranking': ranking_id, 'lens': RANK_LENS})) == compact(current)
    people_first = served.ok(ready, ranking, 'api.standings', {
        'ranking': ranking_id, 'lens': {**RANK_LENS, 'voices': ['people-first']}, 'k': len(TITLES)})
    places = {entry['subject']: i for i, entry in enumerate(people_first)}
    subjects = [entry['subject'] for entry in before['view']['items']]
    assert places[subjects[2]] == 0, ('person pin lost', people_first)
    assert places[subjects[0]] < places[subjects[1]], ('person comparison lost', people_first)
    assert places[subjects[4]] < places[subjects[5]], ('second person comparison lost', people_first)
    # F-TOP-4: the person's confirmed per-mille wins against triage's prior under people first.
    attitudes = row(ready, 'attitudes')
    person_priors = {}
    for history in before['history'].values():
        entry = history['attitude']
        if not (entry['kind'].endswith('ranking.prior') and entry['voice'] == 'self'
                and entry['state'] == 'stated'):
            continue
        record = served.ok(ready, attitudes, 'api.get', {'id': entry['subject']})
        person_priors[record['refs'][-1]] = json.loads(bytes(entry['value']).decode())['per_mille']
    for entry in people_first:
        if entry['subject'] in person_priors:
            assert entry['prior-milli'] == person_priors[entry['subject']], (
                'person prior lost under people first', entry, person_priors)
    old_places = {entry['subject']: i + 1 for i, entry in enumerate(old)}
    moved = [{'title': item['title'], 'from': old_places.get(item['subject']),
              'to': i + 1, 'why': 'triage score prior now counts'}
             for i, entry in enumerate(current)
             for item in before['view']['items'] if item['subject'] == entry['subject']
             if old_places.get(entry['subject']) != i + 1]
    print(json.dumps({'old-both-order': compact(old), 'new-both-order': compact(current),
                      'without-new-agent-rows': compact(without_new_agent_rows),
                      'people-first-order': [entry['subject'] for entry in people_first],
                      'moved': moved}), flush=True)


def prove_681(ready, before, after):
    """The published two-item case is still 681 with exactly new agent priors excluded."""
    ranking = row(ready, 'ranking')
    subject = before['view']['items'][0]['subject']
    ranking_id = after['view']['ranking']
    old = {entry['subject']: entry['score-milli'] for entry in before['view']['order']}
    without_new = {entry['subject']: entry['score-milli'] for entry in served.ok(
        ready, ranking, 'api.order', {'ranking': ranking_id,
            'lens': {**RANK_LENS, 'voices': ['people']}})}
    current = {entry['subject']: entry['score-milli'] for entry in after['view']['order']}
    assert old == without_new and old[subject] == 681, (old, without_new)
    assert current[subject] == 704, (old, current)
    print(json.dumps({'two-item-score': {'before': old[subject],
                      'after': current[subject], 'without-triage-priors': without_new[subject]}}), flush=True)


def preserved(before, after, name):
    expected = before['view'].copy()
    actual = after['view'].copy()
    if name.endswith('after-triage'):
        # The published release writes its sourced agent priors once on first open.
        # The order and its derived worklist order are checked separately.
        expected.pop('order')
        actual.pop('order')
        old_work = expected.pop('work')
        new_work = actual.pop('work')
        assert sorted(json.dumps(entry, sort_keys=True) for entry in old_work) == sorted(
            json.dumps(entry, sort_keys=True) for entry in new_work), (
            name, 'work item changed', old_work, new_work)
    assert actual == expected, (name, 'board view changed', expected, actual)
    for identity, approved in before['access'].items():
        assert identity in after['access'], (name, 'approval identity lost', identity)
        assert approved == after['access'][identity], (name, 'approval changed', identity)
    for identity, role in before['roles'].items():
        assert after['roles'].get(identity) == role, (name, 'role changed', identity)
    for draft, value in before['drafts'].items():
        assert after['drafts'].get(draft) == value, (name, 'pending draft changed', draft)
    old_history = before['history']
    new_history = after['history']
    assert old_history.keys() <= new_history.keys(), (name, 'statement lost', old_history, new_history)
    assert all(new_history[key] == value for key, value in old_history.items()), (
        name, 'person or agent statement changed', old_history, new_history)
    if not name.endswith('after-triage'):
        assert new_history == old_history, (name, 'statement added before triage update', old_history, new_history)
    else:
        added = [value['attitude'] for key, value in new_history.items() if key not in old_history]
        assert all(value['kind'].endswith('ranking.prior')
                   and value['voice'].startswith('agent:') and value['state'] == 'stated'
                   and 'rating scores@1' in value['prov']['source'] for value in added), (
            name, 'unexpected statement', added)


def run_stage(paths, home, use_old, name, before=None, titles=TITLES):
    folders = [paths['agent'], *[paths[('old-' if item in use_old else '') + item]
                for item in STACK[1:]]]
    process, ready, mods = served.start('local', home, folders)
    try:
        triage = row(ready, 'triage')
        if name.endswith('initial'):
            source = ''.join(f'- {title}\n' for title in titles)
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': source,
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
            assert len(view['items']) == len(titles), view
            subjects = [entry['subject'] for entry in view['items']]
            first, second = subjects[:2]
            dimensions = {entry['name']: entry['id'] for entry in view['dimensions']}
            scored_subjects = subjects if len(titles) >= 6 else subjects[:1]
            for index, subject in enumerate(scored_subjects):
                for dimension, milli in [('importance', 8000 - index * 100),
                                         ('urgency', 7000 + index * 100),
                                         ('effort', 3000 + index * 100)]:
                    action(ready, triage, 'api.rate', {'board': board, 'subject': subject,
                        'dimension': dimensions[dimension], 'milli': milli})
            action(ready, triage, 'api.prefer', {'board': board, 'a': first,
                                                'b': second, 'choice': 'a'})
            if len(titles) >= 6:
                action(ready, triage, 'api.prefer', {'board': board, 'a': subjects[4],
                                                    'b': subjects[5], 'choice': 'a'})
            attitudes = row(ready, 'attitudes')
            drafts = served.ok(ready, attitudes, 'api.drafts', {'space': SPACE})
            assert drafts, 'old board made no drafts to confirm'
            action(ready, attitudes, 'owner.confirm', {'space': SPACE, 'decisions': [
                {'id': entry['id'], 'action': 'confirm', 'value': None} for entry in drafts]})
            # Published Triage creates score-prior drafts when it reads the now
            # confirmed Rating scores, not while Rating's own drafts are pending.
            served.ok(ready, triage, 'api.get', {'board': board, 'lens': LENS})
            drafts = served.ok(ready, attitudes, 'api.drafts', {'space': SPACE})
            prior_drafts = [entry for entry in drafts if entry['kind'].endswith('ranking.prior')]
            # Keep one old score prior pending to prove that it enters only after
            # Triage states its own value on first open. First item's prior stays confirmed.
            pending_prior = next((entry for entry in prior_drafts
                if served.ok(ready, attitudes, 'api.get', {'id': entry['subject']})['refs'][-1]
                == subjects[3]), None) if len(titles) >= 6 else next(iter(prior_drafts), None)
            assert pending_prior, ('old scored board has no unconfirmed prior', drafts)
            decisions = [
                {'id': entry['id'], 'action': 'confirm', 'value': None} for entry in drafts
                if entry['id'] != pending_prior['id']]
            if decisions:
                action(ready, attitudes, 'owner.confirm', {'space': SPACE, 'decisions': decisions})
            if len(titles) >= 6:
                action(ready, triage, 'api.pin', {
                    'board': board, 'subject': subjects[2], 'pinned': True})
                pin_drafts = [entry for entry in served.ok(ready, attitudes, 'api.drafts',
                    {'space': SPACE}) if entry['kind'].endswith('ranking.pin')]
                assert pin_drafts, 'old pin made no draft'
                action(ready, attitudes, 'owner.confirm', {'space': SPACE, 'decisions': [
                    {'id': entry['id'], 'action': 'confirm', 'value': None} for entry in pin_drafts]})
            action(ready, triage, 'api.set-lens', {'board': board,
                                                 'lens': {'population': 'people-first', 'basis': 'both'}})
            for role in served.ok(ready, attitudes, 'api.roles', {'space': SPACE}):
                action(ready, attitudes, 'owner.enable-role', {'space': SPACE,
                    'identity': role['identity'], 'name': role['name'], 'enabled': True})
        else:
            boards = served.ok(ready, triage, 'api.list-boards', {})
            assert len(boards) == 1, (name, boards)
            board = boards[0]['id']
        before_open = None
        if name.endswith('after-triage'):
            before_open = ranking_evidence(ready, before['view'])
        current = snapshot(ready, board)
        assert [item['title'] for item in current['view']['items']] == list(titles)
        if before is not None:
            preserved(before, current, name)
        if before_open is not None:
            after_open = ranking_evidence(ready, current['view'])
            scored = [entry['subject'] for entry in current['view']['ratings'] if entry['score'] is not None]
            prove_first_open(ready, before_open, after_open,
                f"agent:{row(ready, 'ranking')['identity']}/for:{triage['identity']}", scored)
            if len(titles) >= 6:
                prove_order(ready, before, current)
            else:
                prove_681(ready, before, current)
            for opening in ('second', 'third'):
                again = snapshot(ready, board)
                assert again['history'] == current['history'], f'{opening} opening wrote Attitudes'
                assert again['view'] == current['view'], f'{opening} opening changed board'
                assert ranking_evidence(ready, current['view']) == after_open, (
                    f'{opening} opening wrote Ranking')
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
        old_approvals = []
        for _ in range(5):
            if refusal.get('err') != 'not_granted':
                break
            pending = served.ok(ready, row(ready, 'attitudes'), 'owner.access', {'space': SPACE})
            old_approvals.append([entry['identity'] for entry in pending
                                  if (set(entry['declared-reads']) - set(entry['approved-reads'])
                                      or set(entry['declared-writes']) - set(entry['approved-writes']))])
            approve(ready)
            refusal = served.call(ready, triage, 'api.open-board', args)
        assert refusal == {'err': 'kind_not_owned'}, refusal
        assert served.ok(ready, triage, 'api.list-boards', {}) == []
        print(json.dumps({'publisher-old-approvals': old_approvals,
                          'publisher-old-refusal': refusal['err'], 'boards': 0}), flush=True)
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
        attitudes = row(ready, 'attitudes')
        self_state = served.ok(ready, attitudes, 'owner.self-state-access', {'space': SPACE})
        for identity in (row(ready, 'rating')['identity'], row(ready, 'ranking')['identity']):
            if identity not in self_state:
                served.ok(ready, attitudes, 'owner.allow-self-state', {
                    'space': SPACE, 'identity': identity})
                approvals.append([f'allow {identity} to state as you'])
        for _ in range(10):
            done = served.call(ready, triage, 'api.continue-import', {'board': board})
            assert 'ok' in done, done
            if done['ok']:
                break
        before = served.ok(ready, triage, 'api.get', {'board': board, 'lens': LENS})
        assert len(before['items']) == len(TITLES), before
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
    # RELEASE_STAGE_DIR is an opt-in local build cache for iterating on assertions.
    # CI leaves it unset and compiles every historical and current module from source.
    cache = Path(os.environ['RELEASE_STAGE_DIR']).resolve() if os.environ.get('RELEASE_STAGE_DIR') else None
    if cache:
        cache.mkdir(parents=True, exist_ok=True)
    context = nullcontext(cache) if cache else tempfile.TemporaryDirectory(
        prefix='triage-release-', dir=ROOT.parent)
    with context as folder:
        folder = Path(folder)
        marker = folder / 'built.json'
        current = {name: command('git', '-C', str(PROVIDERS / name), 'rev-parse', 'HEAD').strip()
                   for name in ('attitudes', 'rating', 'ranking', 'deliberation')}
        expected = {'old': OLD, 'current': current, 'runner': OLD_HOME_RUNNER}
        reused = cache is not None and marker.is_file()
        if reused:
            assert json.loads(marker.read_text()) == expected, 'cached modules have different pins'
            keys = ['agent', *STACK[1:], *[f'old-{name}' for name in OLD]]
            paths = {key: folder / key for key in keys}
            assert all((path / 'logic.wasm').is_file() for path in paths.values()), paths
        else:
            assert not cache or not any(cache.iterdir()), 'incomplete RELEASE_STAGE_DIR; choose an empty directory'
            paths = stage(folder)
        runner_source = folder / 'old-home-runner'
        if not reused:
            runner_source.mkdir()
            checkout = PROVIDERS / 'attitudes'
            if subprocess.run(['git', '-C', str(checkout), 'cat-file', '-e',
                               f'{OLD_HOME_RUNNER}^{{commit}}'], capture_output=True).returncode:
                command('git', '-C', str(checkout), 'fetch', '--depth', '1', 'origin', OLD_HOME_RUNNER)
            archive = folder / 'runner.tar'
            command('git', '-C', str(checkout), 'archive', '--format=tar', '-o', str(archive),
                    OLD_HOME_RUNNER, 'runner')
            with tarfile.open(archive) as contents:
                contents.extractall(runner_source, filter='data')
            archive.unlink()
        runner_source = runner_source / 'runner'
        runner_target = ROOT.parent / '.triage-release-runner-target'
        if not reused:
            command('cargo', 'build', '--manifest-path', str(runner_source / 'Cargo.toml'),
                    '--locked', env=dict(os.environ, CARGO_TARGET_DIR=str(runner_target)))
        runner = runner_target / 'debug/attitudes-release-runner'
        served.RUNNER = runner
        served.ROOT = ROOT
        build_env = dict(os.environ, CARGO_TARGET_DIR=str(folder / 'cargo-target'))
        if not reused:
            for key in ('agent', 'system-one', 'gateway', 'vault', *OLD, *[f'old-{key}' for key in OLD]):
                command('watane-dev', 'test', '--dir', str(paths[key]), env=build_env)
            if cache:
                marker.write_text(json.dumps(expected, sort_keys=True))
        for name in ('home', 'publisher-home'):
            if cache:
                shutil.rmtree(folder / name, ignore_errors=True)
        for label, titles in (('six', TITLES), ('two', TITLES[:2])):
            home = folder / f'{label}-home'
            if cache:
                shutil.rmtree(home, ignore_errors=True)
            old = set(OLD)
            baseline = run_stage(paths, home, old, f'{label}-initial', titles=titles)
            for name in ('attitudes', 'rating', 'ranking', 'deliberation', 'triage'):
                old.remove(name)
                run_stage(paths, home, old, f'{label}-after-{name}', baseline, titles=titles)
        publisher(paths, folder / 'publisher-home')
    print('release upgrade: local home survives', flush=True)


if __name__ == '__main__':
    main()
