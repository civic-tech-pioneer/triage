"""S345-1 (#70): a board of 300 items loads and refreshes on rating's scores-changed without a fuel error.

Runs the real programs from the sibling checkouts (override with RATING_MOD_DIR and the like,
AGENT_MOCK_DIR) on a fresh home: opens a 300-item board, approves every declared kind, imports it through
`continue-import`, reads it with `get` under both lenses, then rates one item's importance through triage's
page as a draft, confirms it on Attitudes as the person does (the stated rating fires `scores-changed`,
which bridges a prior) and reads the board again.

Slow: about five minutes. The cause found in S345 is rating's `scores`, which read each entry's override
in its own C1 call (a whole-space read each); that call alone runs out of the host's fuel near 230
entries. This test passes once rating reads them in one call. Pass the size as the first argument.
"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the mod folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regress_S345_triage_item_read import call, serve  # noqa: E402  (the shared real-programs set-up)

SPACE = 'big'
FUEL = '"limit":"fuel"'


def approve_all(preview):
    for row in call(preview, 'attitudes', 'owner.access', {'space': SPACE})['ok']:
        call(preview, 'attitudes', 'owner.approve', {'space': SPACE, 'identity': row['identity'], 'reads': row['declared-reads'], 'writes': row['declared-writes']})


def main():
    size = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    failures = []
    with tempfile.TemporaryDirectory(prefix='triage-s345-large-') as tmp:
        tmp = Path(tmp)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            plan = ''.join(f'- Item {index}\n' for index in range(size))
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': plan, 'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            opened = {}
            for _ in range(4):
                opened = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                approve_all(preview)
            assert 'ok' in opened, opened
            board = opened['ok']
            for _ in range(size + 10):
                done = call(preview, 'triage', 'api.continue-import', {'board': board})
                if 'err' in done and FUEL in done['err']:
                    failures.append(('regress_S345_import_fuel', done['err']))
                    break
                if done.get('ok') is True:
                    break
                if 'err' in done:
                    approve_all(preview)
            views = {}
            for population in ['both', 'people']:
                view = call(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': population}})
                views[population] = view
                if 'ok' not in view or len(view['ok']['items']) != size:
                    failures.append((f'regress_S345_get_{population}', str(view)[:300]))
            if 'ok' in views['both']:
                current = views['both']['ok']
                importance = next(dim['id'] for dim in current['dimensions'] if dim['name'] == 'importance')
                subject = current['items'][5]['subject']
                rated = call(preview, 'triage', 'api.rate', {'board': board, 'subject': subject, 'dimension': importance, 'milli': 8000})
                assert 'ok' in rated, rated
                drafts = call(preview, 'attitudes', 'api.drafts', {'space': SPACE})['ok']
                confirmed = call(preview, 'attitudes', 'owner.confirm', {'space': SPACE,
                    'decisions': [{'id': draft['id'], 'action': 'confirm', 'value': None} for draft in drafts]})
                assert 'ok' in confirmed, confirmed
                scored = None
                for _ in range(60):  # scores-changed reaches triage as an event: wait for the bridged view
                    view = call(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'both'}})
                    if 'err' in view:
                        failures.append(('regress_S345_get_after_scores_changed', view['err'][:300]))
                        break
                    scored = next((row for row in view['ok']['ratings'] if row['subject'] == subject and row['score'] is not None), None)
                    if scored:
                        break
                    time.sleep(1)
                if not scored and not failures:
                    failures.append(('regress_S345_scores_changed_refresh', 'the stated rating never showed in the board'))
            print(json.dumps(failures))
            assert not failures, failures
            print(f'regress_S345_large_board: ok ({size} items)')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')], env=env, capture_output=True)


if __name__ == '__main__':
    main()
