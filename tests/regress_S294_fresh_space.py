"""S294 (#18): Create board on a fresh space needs one approval round, two on a home's first board (TECHNICAL 4, 7).

Runs the real programs from the sibling checkouts (attitudes, rating, ranking, deliberation, system-one; or
<NAME>_MOD_DIR) with the agentic-harness mock (AGENT_MOCK_DIR). Each refused attempt is followed by approving
everything declared in that space, as the person does on Attitudes before coming back to the page.
"""
import json, os, subprocess, tempfile
from pathlib import Path
from regress_S275_board import ROOT, approve_all, command, copy_mod, page

def attempts(preview, space):
    args = {'space': space, 'source': 'plan.md', 'markdown': '- Alpha\n- Beta\n', 'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
    for attempt in range(1, 6):
        if 'ok' in page(preview, 'triage', 'api.open-board', args):
            return attempt
        approve_all(preview, space)
    return None

def main():
    mock = Path(os.environ['AGENT_MOCK_DIR']).resolve()
    with tempfile.TemporaryDirectory(prefix='triage-s294-') as tmp:
        tmp = Path(tmp)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        copy_mod(ROOT, tmp / 'triage')
        for name in ['attitudes', 'rating', 'ranking', 'deliberation', 'system-one']:
            copy_mod(Path(os.environ.get(name.upper().replace('-', '_') + '_MOD_DIR', ROOT.parent / name)), tmp / name)
        (tmp / 'attitudes/.watane-dev.json').write_text(json.dumps({'local_providers': {'agent': str(mock)}}))
        for name in ['rating', 'ranking']:
            (tmp / name / '.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes')}}))
        (tmp / 'deliberation/.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes'), 'agent': str(mock), 'system-one': str(tmp / 'system-one')}}))
        (tmp / 'triage/.watane-dev.json').write_text(json.dumps({'local_providers': {name: str(tmp / name) for name in ['attitudes', 'rating', 'ranking', 'deliberation']}}))
        out = command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env)
        preview = json.loads(out.splitlines()[-1])['result']
        try:
            first = attempts(preview, 'first')
            second = attempts(preview, 'second')
            # Before S294: 4 attempts on a fresh home (one approval round per provider).
            assert first == 3, ('regress_S294_first_board_two_rounds', first)
            assert second == 2, ('regress_S294_fresh_space_one_round', second)
            print('regress_S294_fresh_space: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')], env=env, capture_output=True)

if __name__ == '__main__':
    main()
