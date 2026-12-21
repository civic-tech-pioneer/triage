"""S616 red: a proposal asked for before the person approves triage.proposal.

The board view must keep loading after the refused ask, and once the person approves, no proposal
may be listed as waiting for a decision that has no draft in Attitudes (F-ITM-6).
"""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
from regress_S345_triage_item_read import serve  # noqa: E402
from regress_S613_judge import approve, call, ok  # noqa: E402

SPACE = 's616-ungranted'
PROPOSAL = 'local/triage#triage.proposal'
LENS = {'population': 'people'}


def approve_without_proposal(preview):
    """What a board made before S616 holds: every kind approved except triage.proposal."""
    for row in ok(preview, 'attitudes', 'owner.access', {'space': SPACE}):
        keep = lambda kinds: [k for k in kinds if k != PROPOSAL]  # noqa: E731
        ok(preview, 'attitudes', 'owner.approve', {'space': SPACE, 'identity': row['identity'],
           'reads': keep(row['declared-reads']), 'writes': keep(row['declared-writes'])})


def main():
    with tempfile.TemporaryDirectory(prefix='triage-s616-ungranted-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': '- One\n- Two\n',
                    'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            for _ in range(6):
                opened = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                approve_without_proposal(preview)
            board = opened['ok']
            approve_without_proposal(preview)
            for _ in range(10):
                step = call(preview, 'triage', 'api.continue-import', {'board': board})
                if step.get('ok'):
                    break
                approve_without_proposal(preview)
            assert 'ok' in call(preview, 'triage', 'api.get', {'board': board, 'lens': LENS})
            prompt = 'Suggest one task.'
            ok(preview, 'agent', 'script.install', {'profile': 'mock-proposer', 'subject': prompt, 'failed': False,
               'answer': json.dumps([{'type': 'text', 'text': json.dumps([{'title': 'Later', 'body': 'b'}])}])})
            ok(preview, 'agent', 'script.allow', {'client': 'local/triage', 'profile': 'mock-proposer'})
            refused = call(preview, 'triage', 'api.propose',
                           {'board': board, 'profile': 'mock-proposer', 'prompt': prompt, 'key': 'first'})
            assert refused.get('err') == 'not_granted', refused
            seen = call(preview, 'triage', 'api.get', {'board': board, 'lens': LENS})
            assert 'ok' in seen, f'board view lost after a refused ask: {seen}'
            approve(preview, SPACE)
            view = ok(preview, 'triage', 'api.get', {'board': board, 'lens': LENS})
            drafts = {row['subject'] for row in ok(preview, 'attitudes', 'api.drafts', {'space': SPACE})
                      if row['kind'] == PROPOSAL}
            stuck = [row['title'] for row in view['proposals'] if row['subject'] not in drafts]
            assert not stuck, f'listed as waiting, but no draft in Attitudes to accept or drop: {stuck}'
            print('regress_S616_ungranted_proposal: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()
