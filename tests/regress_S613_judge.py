"""S613 served F-AGT-1/F-TOP-1..4 proof with Deliberation and scripted System One.

The System One provider is always its scripted fake; this test never reaches Jev or a key.
"""
import os
import sys
sys.dont_write_bytecode = True
import json
import urllib.error
import urllib.request
from urllib.parse import urlparse
import subprocess
import shutil
from contextlib import contextmanager
import time
from pathlib import Path

from regress_S345_triage_item_read import ROOT, check_pins, serve

def call(preview, package, name, args):
    port = urlparse(preview['api']).port
    url = next(row['url'] for row in preview['pages']
               if (urlparse(row['url']).hostname or '').split('.')[0] == package)
    request = urllib.request.Request(f'http://localhost:{port}/call', json.dumps({'fn': name, 'args': args}).encode(),
        headers={'Host': urlparse(url).netloc, 'Origin': url.rstrip('/'), 'Content-Type': 'application/json'})
    try:
        return json.load(urllib.request.urlopen(request))['value']
    except urllib.error.HTTPError as error:
        return {'err': error.read().decode()}


@contextmanager
def run_dir():
    path = ROOT.parent / '.s613-run'
    if path.exists():
        raise RuntimeError(f'previous S613 run still exists: {path}')
    path.mkdir()
    try:
        yield path
    finally:
        shutil.rmtree(path)


LENS = {'population': 'people-first'}
FULL = {'voices': 'both', 'basis': 'both', 'dropped': []}
PLAN = '- Alpha\n- Beta\n- Gamma\n- Delta\n'


def ok(preview, package, name, args):
    value = call(preview, package, name, args)
    assert 'ok' in value, (package, name, value)
    return value['ok']


def approve(preview, space):
    for row in ok(preview, 'attitudes', 'owner.access', {'space': space}):
        ok(preview, 'attitudes', 'owner.approve', {'space': space, 'identity': row['identity'],
           'reads': row['declared-reads'], 'writes': row['declared-writes']})


def confirm(preview, space):
    drafts = ok(preview, 'attitudes', 'api.drafts', {'space': space})
    if drafts:
        ok(preview, 'attitudes', 'owner.confirm', {'space': space, 'decisions': [
            {'id': row['id'], 'action': 'confirm', 'value': None} for row in drafts]})
    return drafts


def test_top(preview, ident, space):
    for _ in range(10):
        result = call(preview, 'triage', 'api.test-top', {'board': ident})
        if 'ok' in result:
            return
        assert result.get('err') == 'not_granted', result
        approve(preview, space)
    raise AssertionError(('test-top', result))


def board(preview, space, roles, markdown=PLAN):
    args = {'space': space, 'source': 'plan.md', 'markdown': markdown,
            'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': roles}
    for _ in range(10):
        result = call(preview, 'triage', 'api.open-board', args)
        if 'ok' in result:
            break
        approve(preview, space)
    assert 'ok' in result, result
    ident = result['ok']
    approve(preview, space)
    for _ in range(12):
        if ok(preview, 'triage', 'api.continue-import', {'board': ident}):
            break
    return ident


def view(preview, ident):
    return ok(preview, 'triage', 'api.get', {'board': ident, 'lens': LENS})


def roots(preview, space, question):
    record = next(row for row in ok(preview, 'deliberation', 'api.list', {'space': space})
                  if row['id'] == question)
    return record['roots']


def impressions(preview, space, question, node):
    detail = ok(preview, 'deliberation', 'api.inspect-question', {
        'space': space, 'question': question, 'node': node, 'lens': FULL})
    return [entry for entry in detail['entries'] if entry['kind'].endswith('deliberation.impression')]


def wait_for_jev(preview, space, question, seconds=90):
    root = roots(preview, space, question)[0]
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if impressions(preview, space, question, root):
            return
        time.sleep(0.5)
    assert impressions(preview, space, question, root), question


def main():
    check_pins()
    with run_dir() as directory:
        env = dict(os.environ, WATANE_HOME=str(Path(directory) / 'home'))
        env['SYSTEM_ONE_MOD_DIR'] = str(Path(os.environ.get('PROVIDERS_DIR', ROOT.parent)) / 'system-one' / 'fake')
        previous = os.environ.get('SYSTEM_ONE_MOD_DIR')
        os.environ['SYSTEM_ONE_MOD_DIR'] = env['SYSTEM_ONE_MOD_DIR']
        try:
            preview = serve(Path(directory), env)
        finally:
            if previous is None:
                os.environ.pop('SYSTEM_ONE_MOD_DIR', None)
            else:
                os.environ['SYSTEM_ONE_MOD_DIR'] = previous
        try:
            space = 's613-judge'
            ident = board(preview, space, ['judge'])
            # The agent-voice bridge is visible under people-first; person
            # comparisons still govern the item order.
            ok(preview, 'triage', 'api.set-lens', {'board': ident, 'lens': LENS})
            items = [row['subject'] for row in view(preview, ident)['items']]
            # Two person comparisons establish a top without fixing Gamma over
            # Delta; their score priors decide that edge.
            for first, second in zip(items, items[1:3]):
                ok(preview, 'triage', 'api.prefer', {
                    'board': ident, 'a': first, 'b': second, 'choice': 'a'})
                confirm(preview, space)
            # Gamma begins just ahead of Delta on its own score. Its later
            # "holds up" answer alone can then move Delta into the top.
            for dimension in view(preview, ident)['dimensions']:
                if dimension['name'] in ('importance', 'urgency', 'effort'):
                    for subject in items[:2]:
                        ok(preview, 'triage', 'api.rate', {'board': ident, 'subject': subject,
                            'dimension': dimension['id'],
                            'milli': 1000 if dimension['name'] == 'effort' else 9000})
                        confirm(preview, space)
                    ok(preview, 'triage', 'api.rate', {'board': ident, 'subject': items[3],
                        'dimension': dimension['id'],
                        'milli': 5000 if dimension['name'] == 'effort' else 4400})
                    confirm(preview, space)
                    ok(preview, 'triage', 'api.rate', {'board': ident, 'subject': items[2],
                        'dimension': dimension['id'], 'milli': 5000})
                    confirm(preview, space)
            for _ in range(8):
                confirm(preview, space)
            # Opening the first top declares the judge roles. Deliberation waits for the owner.
            test_top(preview, ident, space)
            assert view(preview, ident)['tested'], 'Test the top should open the questions'
            # F2.1: pressing again while roles are off, then waiting 30s, must not
            # spend the judge round. Enabling roles needs no further triage call.
            test_top(preview, ident, space)
            time.sleep(30)
            waiting = view(preview, ident)['tested']
            assert waiting and all(row['judge-waiting'] for row in waiting), waiting  # P3.2 role-off
            names = {r['name'] for r in ok(preview, 'attitudes', 'api.roles', {'space': space})}
            assert {'judge-claim', 'judge-edge'} <= names, names
            for name in ('judge-claim', 'judge-edge'):
                ok(preview, 'attitudes', 'owner.enable-role', {
                    'space': space, 'identity': 'local/deliberation', 'name': name, 'enabled': True})
            first = view(preview, ident)
            assert len(first['order']) == 4, first['order']
            top = first['order'][:3]
            assert {row['subject'] for row in top} == set(items[:3]), first['order']
            questions = {row['subject']: row['question'] for row in first['tested']}
            assert set(row['subject'] for row in top) <= questions.keys(), (top, questions)  # F-TOP-1
            assert len({questions[row['subject']] for row in top}) == 3, questions
            for subject in [row['subject'] for row in top]:
                question = questions[subject]
                assert ok(preview, 'deliberation', 'api.governance', {
                    'space': space, 'question': question})['judges'] == ['jev']
                wait_for_jev(preview, space, question)  # F-AGT-1 scripted Jev, triage-opened
            spoken = {row['subject']: row for row in view(preview, ident)['tested']}
            assert all(not spoken[row['subject']]['judge-waiting'] for row in top), spoken  # P3.2 impression read
            other = 's613-no-judge'
            assert not [r for r in ok(preview, 'attitudes', 'api.roles', {'space': other})
                        if r['name'] in ('judge-claim', 'judge-edge') and r['enabled']]
            quiet = board(preview, other, ['judge'], '- Quiet\n- Other\n')
            quiet_items = [row['subject'] for row in view(preview, quiet)['items']]
            ok(preview, 'triage', 'api.prefer', {'board': quiet, 'a': quiet_items[0], 'b': quiet_items[1], 'choice': 'a'})
            confirm(preview, other)
            test_top(preview, quiet, other)
            for row in view(preview, quiet)['tested']:
                assert row['judge-waiting'], row  # P3.2 role-off quiet board
                assert ok(preview, 'deliberation', 'api.governance', {
                    'space': other, 'question': row['question']})['judges'] == ['jev']
            for _ in range(40):
                time.sleep(0.25)
            history = ok(preview, 'attitudes', 'api.history', {'space': other,
                'kinds': ['local/deliberation#deliberation.impression'], 'subjects': None})
            assert not history, history  # S613-2 AC1: role-off silence, even in storage.
            outgoing = top[2]['subject']
            question = questions[outgoing]
            root = roots(preview, space, question)[0]
            assert any(row['node'] == root for row in ok(preview, 'deliberation', 'api.cruxes', {
                'space': space, 'question': question, 'lens': FULL}))  # F-TOP-2: person answers a crux
            draft = ok(preview, 'deliberation', 'api.stance', {
                'space': space, 'node': root, 'per-mille': 0, 'basis': 'opinion', 'mode': 'draft'})
            ok(preview, 'attitudes', 'owner.confirm', {'space': space, 'decisions': [
                {'id': draft, 'action': 'confirm', 'value': None}]})
            test_top(preview, ident, space)
            changed = view(preview, ident)
            assert any(row['subject'] == outgoing and row['holds-up'] is not None
                       for row in changed['tested']), changed['tested']  # F-TOP-2, F-TOP-4
            holds = next(dimension['id'] for dimension in changed['dimensions'] if dimension['name'] == 'holds up')
            judges = ok(preview, 'rating', 'api.agent-judges', {'scale': changed['scale']})
            assert judges == [{'mod': 'local/triage', 'dimension': holds}], judges  # F-TOP-4: only triage judges holds up
            stated = ok(preview, 'rating', 'api.inspect', {'scale': changed['scale'],
                'subject': outgoing, 'dimension': holds})
            assert any(row['state'] == 'stated' and row['voice'].startswith('agent:')
                       and f'deliberation answer@1 {question}' in row['source'] for row in stated), stated  # F-TOP-4
            view(preview, ident)
            assert ok(preview, 'rating', 'api.agent-judges', {'scale': changed['scale']}) == judges
            # The answer changes an agent prior and moves the item out of the
            # top without a second person action.
            for _ in range(8):
                changed = view(preview, ident)
                before_score = next(row['score-milli'] for row in first['order'] if row['subject'] == outgoing)
                after_score = next(row['score-milli'] for row in changed['order'] if row['subject'] == outgoing)
                if after_score < before_score:
                    break
                time.sleep(2)
            assert after_score < before_score, (before_score, after_score)  # F-TOP-2
            assert {row['subject']: row['question'] for row in changed['tested']}[outgoing] == question  # F-TOP-3
            entrant = next(item for item in items if item not in {row['subject'] for row in top})
            for _ in range(8):
                changed = view(preview, ident)
                if outgoing not in [row['subject'] for row in changed['order'][:3]]:
                    break
                time.sleep(2)
            assert outgoing not in [row['subject'] for row in changed['order'][:3]], changed['order']
            assert set(row['subject'] for row in changed['order'][:3]) - set(row['subject'] for row in top) == {entrant}
            # The order read can win the race with its order-changed event.
            for _ in range(10):
                changed = view(preview, ident)
                if entrant in {row['subject'] for row in changed['tested']}:
                    break
                time.sleep(1)
            assert {row['subject']: row['question'] for row in changed['tested']}[entrant] not in questions.values()
            # F2.2: an entrant opened by order_changed speaks without Test the top.
            wait_for_jev(preview, space, {row['subject']: row['question'] for row in changed['tested']}[entrant])
            assert question in {row['id'] for row in ok(preview, 'deliberation', 'api.list', {'space': space})}
            # P2.3: reopening an existing board cannot change its stored Judge choice.
            assert board(preview, space, [], PLAN) == ident
            assert view(preview, ident)['deliberation-roles'] == ['judge']
            print('regress_S613_judge: ok (scripted judge, grants, top and bridge)')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(Path(directory) / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()
