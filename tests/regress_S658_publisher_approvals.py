"""A page-default board needs only named approval rounds (TECHNICAL 6; F-ITM-1)."""

import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'proof'))
sys.path.insert(0, str(ROOT / 'tests'))
import S652 as served  # noqa: E402
import release_upgrade as upgrade  # noqa: E402

SPACE = 'page-defaults'
ARGS = {'space': SPACE, 'source': 'plan.md', 'markdown': upgrade.SOURCE,
        'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': ['proposer', 'judge']}
NAMED_ROUNDS = [{'rating', 'ranking', 'triage'}, {'rating', 'ranking'}, {'deliberation'}]


def pending(ready):
    rows = served.ok(ready, upgrade.row(ready, 'attitudes'), 'owner.access', {'space': SPACE})
    return {e['identity'].rsplit('/', 1)[1]: e for e in rows
            if set(e['declared-reads']) - set(e['approved-reads'])
            or set(e['declared-writes']) - set(e['approved-writes'])}


def approve(ready, names):
    for name, entry in pending(ready).items():
        if name in names:
            served.ok(ready, upgrade.row(ready, 'attitudes'), 'owner.approve', {'space': SPACE,
                'identity': entry['identity'], 'reads': entry['declared-reads'],
                'writes': entry['declared-writes']})


def main():
    folder = Path(os.environ['STACK_DIR'])
    paths = {name: folder / ('agent' if name == 'agentic-harness/mock' else name)
             for name in upgrade.STACK}
    served.RUNNER = Path(os.environ['RUNNER'])
    folders = [paths[name] for name in upgrade.STACK]
    with tempfile.TemporaryDirectory() as home:
        process, ready, _ = served.start('shared', home, folders)
        try:
            triage = upgrade.row(ready, 'triage')
            rounds = list(NAMED_ROUNDS)
            while True:
                result = served.call(ready, triage, 'api.open-board', ARGS)
                if 'ok' in result:
                    board = result['ok']
                    break
                assert result == {'err': 'not_granted'} and rounds, (result, pending(ready).keys())
                names = rounds.pop(0)
                assert set(pending(ready)) == names, ('approval round', set(pending(ready)), names)
                approve(ready, names)
            while served.ok(ready, triage, 'api.continue-import', {'board': board}) is not True:
                pass
            assert len(rounds) == 1, ('the first two approval rounds were not checked', rounds)
            view = served.ok(ready, triage, 'api.get', {'board': board, 'lens': upgrade.LENS})
            subject = view['items'][0]['subject']
            assert all(row['subject'] != subject for row in view['order']), ('item was placed before scoring', view['order'])
            for dimension in view['dimensions']:
                served.ok(ready, triage, 'api.rate', {'board': board, 'subject': subject,
                    'dimension': dimension['id'], 'milli': 7000})
            view = served.ok(ready, triage, 'api.get', {'board': board, 'lens': upgrade.LENS})
            assert any(row['subject'] == subject for row in view['order']), view['order']
            assert view['test-issue'] == 'not_granted', ('first score did not ask for Deliberation', view['test-issue'])
            names = rounds.pop(0)
            assert set(pending(ready)) == names, ('third approval round', set(pending(ready)), names)
            approve(ready, names)
            served.ok(ready, triage, 'api.test-top', {'board': board})
            view = served.ok(ready, triage, 'api.get', {'board': board, 'lens': upgrade.LENS})
            assert view['test-issue'] is None, ('test did not resume after Deliberation approval', view['test-issue'])
            assert view['tested'], 'top was not tested after approval'
            assert not rounds, ('named approval round unused', rounds)
            assert not pending(ready), ('unnamed approval pending', sorted(pending(ready)))
        finally:
            served.stop(process)


if __name__ == '__main__':
    main()
