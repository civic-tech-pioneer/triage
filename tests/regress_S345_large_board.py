"""S355-1 AC1 (F-RAT-2, F-RNK-2): 300 real-program items import and refresh.

Defaults to 300 items; pass a different size as the first argument. Uses sibling
checkouts, with RATING_MOD_DIR to point at rating main. Slow: it builds all
providers and confirms a draft on Attitudes to exercise scores-changed.
"""
import json, os, subprocess, sys, tempfile, time
from pathlib import Path

sys.dont_write_bytecode = True  # no __pycache__ in the mod folder
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regress_S345_triage_item_read import call, check_pins, serve  # noqa: E402  (the shared real-programs set-up)

SPACE = 'big'
FUEL = '"limit":"fuel"'


def approve_all(preview):
    for row in call(preview, 'attitudes', 'owner.access', {'space': SPACE})['ok']:
        call(preview, 'attitudes', 'owner.approve', {'space': SPACE, 'identity': row['identity'], 'reads': row['declared-reads'], 'writes': row['declared-writes']})


def main():
    check_pins()
    try:
        size = int(sys.argv[1]) if len(sys.argv) > 1 else 300
    except ValueError:
        raise SystemExit('usage: regress_S345_large_board.py [size: integer >= 6]') from None
    if size < 6:
        raise SystemExit('large-board size must be at least 6 to test rating refresh')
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
            else:
                failures.append(('regress_S345_import_done', str(done)[:300]))
            if failures:
                print(json.dumps(failures))
                assert not failures, failures
            views = {}
            for population in ['both', 'people']:
                view = call(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': population}})
                views[population] = view
                if 'ok' not in view or len(view['ok']['items']) != size:
                    failures.append((f'regress_S345_get_{population}', str(view)[:300]))
            if 'ok' in views['both'] and len(views['both']['ok']['items']) >= 6:
                current = views['both']['ok']
                subject = current['items'][5]['subject']
                for name, milli in [('importance', 8000), ('urgency', 8000), ('effort', 2000)]:
                    dimension = next(dim['id'] for dim in current['dimensions'] if dim['name'] == name)
                    rated = call(preview, 'triage', 'api.rate', {'board': board, 'subject': subject,
                        'dimension': dimension, 'milli': milli})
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
