"""S616 r2 red: an ungranted ask spends no turn and keeps no partial answer."""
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
from regress_S616_ungranted_proposal import LENS, PROPOSAL, SPACE, approve_without_proposal  # noqa: E402


def main():
    with tempfile.TemporaryDirectory(prefix='triage-s616-partial-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        preview = serve(tmp, env)
        try:
            args = {'space': SPACE, 'source': 'plan.md', 'markdown': '- One\n',
                    'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            for _ in range(6):
                opened = call(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                approve_without_proposal(preview)
            board = opened['ok']
            approve_without_proposal(preview)
            for _ in range(10):
                if call(preview, 'triage', 'api.continue-import', {'board': board}).get('ok'):
                    break
                approve_without_proposal(preview)
            prompt = 'Suggest two tasks.'
            request = {'board': board, 'profile': 'mock-proposer', 'prompt': prompt, 'key': 'first'}
            # The mock role is intentionally absent until after grant approval: a premature turn fails.
            refused = call(preview, 'triage', 'api.propose', request)
            assert refused.get('err') == 'not_granted', refused
            before = ok(preview, 'triage', 'api.get', {'board': board, 'lens': LENS})
            assert before['proposals'] == [], before
            assert not [row for row in ok(preview, 'attitudes', 'api.drafts', {'space': SPACE})
                        if row['kind'] == PROPOSAL]
            approve(preview, SPACE)
            answer = [{'title': 'Keep me', 'body': 'a'}, {'title': 'Drop me', 'body': 'b'}]
            ok(preview, 'agent', 'script.install', {'profile': 'mock-proposer', 'subject': prompt, 'failed': False,
               'answer': json.dumps([{'type': 'text', 'text': json.dumps(answer)}])})
            ok(preview, 'agent', 'script.allow', {'client': 'local/triage', 'profile': 'mock-proposer'})
            assert ok(preview, 'triage', 'api.propose', request) == 2
            view = ok(preview, 'triage', 'api.get', {'board': board, 'lens': LENS})
            listed = [row['title'] for row in view['proposals']]
            drafts = [row for row in ok(preview, 'attitudes', 'api.drafts', {'space': SPACE})
                      if row['kind'] == PROPOSAL]
            assert listed == ['Keep me', 'Drop me'] and len(drafts) == 2, (listed, drafts)
            assert {row['subject'] for row in view['proposals']} == {row['subject'] for row in drafts}
            print('regress_S616_refused_ask_partial: ok')
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True)


if __name__ == '__main__':
    main()
