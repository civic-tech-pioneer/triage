"""Served S616 proof with the CI-pinned providers and scripted agent mock only."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'tests'))
from regress_S345_triage_item_read import check_pins, serve  # noqa: E402
from regress_S613_judge import approve, call, confirm, ok, view  # noqa: E402


def retry(preview, space, package, name, args):
    for _ in range(8):
        value = call(preview, package, name, args)
        if 'ok' in value:
            return value['ok']
        assert value.get('err') == 'not_granted', (name, value)
        approve(preview, space)
    raise AssertionError((name, value))


def install(preview, profile, prompt, answer):
    ok(preview, 'agent', 'script.install', {
        'profile': profile, 'subject': prompt,
        'answer': json.dumps([{'type': 'text', 'text': answer}]), 'failed': False,
    })


def main():
    check_pins()
    folder = ROOT.parent / '.s616-run'
    if folder.exists():
        raise RuntimeError(f'previous S616 run still exists: {folder}')
    folder.mkdir()
    env = dict(os.environ, WATANE_HOME=str(folder / 'home'))
    preview = None
    try:
        preview = serve(folder, env)
        space = 's616-proposals'
        source = '- Source one\n- Source two\n'
        args = {'space': space, 'source': 'plan.md', 'markdown': source,
                'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
        ident = retry(preview, space, 'triage', 'api.open-board', args)
        approve(preview, space)
        for _ in range(10):
            if ok(preview, 'triage', 'api.continue-import', {'board': ident}):
                break
        initial = view(preview, ident)
        assert len(initial['items']) == 2, initial
        profile = 'mock-proposer'
        prompt = 'Suggest two small tasks for this board.'
        install(preview, profile, prompt, json.dumps([
            {'title': 'Accepted [work]', 'body': 'A body with ## heading as data'},
            {'title': 'Dropped work', 'body': 'Do not order this'},
        ]))
        ok(preview, 'agent', 'script.allow', {'client': 'local/triage', 'profile': profile})
        proposed = {'board': ident, 'profile': profile, 'prompt': prompt, 'key': 's616-first'}
        assert retry(preview, space, 'triage', 'api.propose', proposed) == 2  # F-ITM-6
        pending = view(preview, ident)
        assert len(pending['proposals']) == 2, pending  # F-ITM-6
        assert len(pending['items']) == 2 and all(row['subject'] in
            {item['subject'] for item in pending['items']} for row in pending['order']), pending
        assert all(row['title'] not in {'Accepted [work]', 'Dropped work'} for row in
                   ok(preview, 'triage', 'api.read-order', {'board': ident})), pending  # F-OUT-3: pending is never ordered
        drafts = [row for row in ok(preview, 'attitudes', 'api.drafts', {'space': space})
                  if row['kind'] == 'local/triage#triage.proposal']
        assert len(drafts) == 2, drafts  # F-ITM-6: new subjects have drafts
        by_subject = {row['subject']: row for row in drafts}
        first, second = [by_subject[row['subject']] for row in pending['proposals']]
        ok(preview, 'attitudes', 'owner.confirm', {'space': space, 'decisions': [
            {'id': first['id'], 'action': 'confirm', 'value': None},
            {'id': second['id'], 'action': 'drop', 'value': None},
        ]})
        accepted = retry(preview, space, 'triage', 'api.get', {'board': ident, 'lens': {'population': 'people'}})
        assert len(accepted['items']) == 3, accepted  # F-ITM-6
        assert not accepted['proposals'], accepted  # dropped leaves no order trace
        subject = first['subject']
        assert any(row['subject'] == subject and row['proposed'] for row in accepted['items'])
        assert all(row['subject'] != second['subject'] for row in accepted['items'])
        retry(preview, space, 'triage', 'api.prefer', {'board': ident,
              'a': subject, 'b': initial['items'][0]['subject'], 'choice': 'a'})
        confirm(preview, space)
        ranked = view(preview, ident)
        assert any(row['subject'] == subject for row in ranked['order']), ranked  # F-ITM-6
        retry(preview, space, 'triage', 'api.reload', {'board': ident, 'markdown': source})
        kept = view(preview, ident)
        assert sum(row['subject'] == subject for row in kept['items']) == 1, kept  # F-ITM-2
        assert all(row['subject'] != second['subject'] for row in kept['items'])  # F-ITM-3
        bad_prompt = 'Suggest hostile work.'
        install(preview, profile, bad_prompt, json.dumps([{'title': 'Bad', 'body': 'x' * 4097}]))
        refused = call(preview, 'triage', 'api.propose', {
            'board': ident, 'profile': profile, 'prompt': bad_prompt, 'key': 's616-bad'})
        assert refused.get('err') == 'invalid_proposal_entry', refused  # F-ITM-5
        assert len(view(preview, ident)['items']) == 3
        print('S616 proof: ok (pinned mock, pending/accepted/dropped/reload/bounds)')
    finally:
        if preview is not None:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(folder / 'triage')],
                           env=env, capture_output=True)
        shutil.rmtree(folder)


if __name__ == '__main__':
    main()
