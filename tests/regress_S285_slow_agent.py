"""S538 slow real-provider proof for awaited rater and comparer turns (TECHNICAL 5).

Builds the pinned 0.2.0 providers, holds a scripted role turn in the agent mock,
then verifies that triage's call waits, preserves claim-held, and completes after
release. Only the real provider path proves claim release across the mods.
"""
import json
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.dont_write_bytecode = True
from regress_S345_triage_item_read import call, check_pins, serve

SPACE = 'awaited-roles'
PLAN = '- Alpha\n- Beta\n- Gamma\n'


def ok(preview, package, name, args):
    result = call(preview, package, name, args)
    assert 'ok' in result, (package, name, result)
    return result['ok']


def approve_all(preview):
    for row in ok(preview, 'attitudes', 'owner.access', {'space': SPACE}):
        ok(preview, 'attitudes', 'owner.approve', {'space': SPACE, 'identity': row['identity'],
           'reads': row['declared-reads'], 'writes': row['declared-writes']})


def enable_roles(preview):
    for role in ok(preview, 'attitudes', 'api.roles', {'space': SPACE}):
        ok(preview, 'attitudes', 'owner.enable-role', {'space': SPACE,
           'identity': role['identity'], 'name': role['name'], 'enabled': True})


def input_for(preview, subject, rating):
    item = ok(preview, 'attitudes', 'api.get', {'id': subject})
    refs = [ok(preview, 'attitudes', 'api.get', {'id': ref}) for ref in item['refs']]
    if rating:
        value = {'body': item['body'], 'title': item['title'], 'type': item['kind'],
                 'refs': [{'title': ref['title'], 'type': ref['kind']} for ref in refs]}
    else:
        value = {'type': item['kind'], 'title': item['title'], 'body': item['body'],
                 'refs': [{'type': ref['kind'], 'title': ref['title']} for ref in refs]}
    return json.dumps(value, sort_keys=True, separators=(',', ':'))


def script(preview, profile, text, answer):
    blocks = json.dumps([{'type': 'text', 'text': json.dumps(list(answer.encode()))}], separators=(',', ':'))
    ok(preview, 'agent', 'script.install', {'profile': profile, 'subject': text,
       'answer': blocks, 'failed': False})
    ok(preview, 'agent', 'script.allow', {'client': 'local/attitudes', 'profile': profile})


def awaited(preview, name, args, profile, text, claim):
    ok(preview, 'agent', 'script.hold', {'profile': profile, 'subject': text})
    with ThreadPoolExecutor(max_workers=1) as pool:
        pending = pool.submit(call, preview, 'triage', name, args)
        try:
            claims = []
            for _ in range(100):
                claims = ok(preview, 'attitudes', 'api.claims', {'space': SPACE})
                if any(row['item'] == claim for row in claims):
                    break
                time.sleep(0.05)
            assert any(row['item'] == claim for row in claims), (name, claims)
            assert not pending.done(), name  # F-AGT-1, F-RNK-1 S538: the page's one call stays awaited.
            held = call(preview, 'triage', name, args)
            expected = 'claim-held' if name == 'api.run-rater' else f'claim-held:{claim}'
            assert held == {'err': expected}, (name, held)  # F-AGT-4 S538: a held claim stays distinct.
        finally:
            ok(preview, 'agent', 'script.release', {'profile': profile, 'subject': text})
        result = pending.result(timeout=30)
        assert 'ok' in result, (name, result)
        return result['ok']


def main():
    check_pins()
    with tempfile.TemporaryDirectory(prefix='triage-s538-roles-') as directory:
        tmp = Path(directory)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            opened = {}
            for _ in range(6):
                opened = call(preview, 'triage', 'api.open-board', {'space': SPACE,
                    'source': 'plan.md', 'markdown': PLAN, 'rater-profile': 'rate-slow',
                    'comparer-profile': 'compare-slow', 'deliberation-roles': []})
                if 'ok' in opened:
                    break
                approve_all(preview)
            assert 'ok' in opened, opened
            board = opened['ok']
            for _ in range(10):
                if ok(preview, 'triage', 'api.continue-import', {'board': board}):
                    break
            view = ok(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'both'}})
            subject = view['items'][0]['subject']
            dim = next(row['id'] for row in view['dimensions'] if row['name'] == 'importance')
            enable_roles(preview)
            rater_args = {'board': board, 'subject': subject, 'dimension': dim}
            first = call(preview, 'triage', 'api.run-rater', rater_args)
            assert first == {'err': 'refused'}, first
            todos = ok(preview, 'attitudes', 'api.current', {'space': SPACE,
                'kinds': ['local/rating#rating.todo'], 'subjects': None})
            assert len(todos) == 1, todos
            marker = todos[0]['subject']
            ask = input_for(preview, marker, True)
            script(preview, 'rate-slow', ask, '8')
            rater = awaited(preview, 'api.run-rater', rater_args, 'rate-slow', ask, marker)
            assert rater.startswith('a:'), rater
            lens = {'voices': [], 'basis': 'both', 'weights': []}
            pair_row = ok(preview, 'ranking', 'api.next-pairs', {'ranking': view['ranking'],
                'lens': lens, 'taker': 'agent:local/ranking/comparer-compare-slow/compare-slow',
                'count': 1})[0]
            pair = pair_row['id']
            ask = input_for(preview, pair, False)
            script(preview, 'compare-slow', ask, 'a')
            compared = awaited(preview, 'api.run-comparer', {'board': board,
                'lens': {'population': 'both'}, 'skip': []}, 'compare-slow', ask, pair)
            assert compared == pair, (compared, pair)  # F-RNK-1 S538: triage names its next-pairs choice.
            inspect = lambda: ok(preview, 'ranking', 'api.inspect', {'ranking': view['ranking'], 'target': pair, 'lens': lens})
            comparer_voice = 'agent:local/ranking/comparer-compare-slow/compare-slow'
            assert any(row['voice'] == comparer_voice and row['state'] == 'stated' for row in inspect())  # F-RNK-4: pinned Ranking comparer owns its answer.
            blocker = {'board': board, 'blocker': pair_row['a'], 'blocked': pair_row['b'], 'present': True}
            ok(preview, 'triage', 'api.set-blocker', blocker)
            ok(preview, 'triage', 'api.bridge', {'board': board, 'lens': {'population': 'both'}})
            assert any(row['voice'].endswith('for:local/triage') and row['state'] == 'stated' for row in inspect())  # F-RNK-4: relation is triage's voice.
            ok(preview, 'triage', 'api.set-blocker', {**blocker, 'present': False})
            ok(preview, 'triage', 'api.bridge', {'board': board, 'lens': {'population': 'both'}})
            assert any(row['voice'] == comparer_voice and row['state'] == 'stated' for row in inspect())  # F-RNK-4: retracting relation preserves comparer.
            print('regress_S285_slow_agent: ok (awaited rater and comparer)')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()
