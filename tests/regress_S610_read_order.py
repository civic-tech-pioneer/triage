"""Slow served-stack proof for F-OUT-1 and F-OUT-3: token read, grants and copy order."""
import json
import importlib.util
import os
import sys
sys.dont_write_bytecode = True
import shutil
import subprocess
import tempfile
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse

ROOT = Path(__file__).resolve().parents[1]
PROVIDERS = Path(os.environ.get('PROVIDERS_DIR', ROOT.parent))


def command(*args, env):
    result = subprocess.run(args, env=env, text=True, capture_output=True, timeout=900)
    if result.returncode:
        raise RuntimeError(f"{args}:\n{result.stdout}\n{result.stderr}")
    return result.stdout


def page(preview, package, name, args):
    port = urlparse(preview['api']).port
    url = next(row['url'] for row in preview['pages'] if urlparse(row['url']).hostname.split('.')[0] == package)
    request = urllib.request.Request(f'http://localhost:{port}/call', json.dumps({'fn': name, 'args': args}).encode(),
                                     headers={'Host': urlparse(url).netloc, 'Origin': url.rstrip('/'), 'Content-Type': 'application/json'})
    return json.load(urllib.request.urlopen(request))['value']


def tool(preview, name, args):
    request = urllib.request.Request(preview['mcp']['url'], json.dumps({
        'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
        'params': {'name': f'triage_api_{name}', 'arguments': args},
    }).encode(), headers={'Authorization': f"Bearer {preview['mcp']['token']}", 'Content-Type': 'application/json'})
    response = json.load(urllib.request.urlopen(request))
    result = response['result'] if 'result' in response else response
    return json.loads(result['content'][0]['text']) if not result['isError'] else result


def approve(preview, space, excluded=()):
    for row in page(preview, 'attitudes', 'owner.access', {'space': space})['ok']:
        reads = [kind for kind in row['declared-reads'] if (row['identity'], kind) not in excluded]
        result = page(preview, 'attitudes', 'owner.approve', {
            'space': space, 'identity': row['identity'], 'reads': reads, 'writes': row['declared-writes'],
        })
        assert 'ok' in result, result


def main():
    with tempfile.TemporaryDirectory(prefix='triage-s610-') as name:
        tmp = Path(name)
        env = dict(os.environ, WATANE_HOME=str(tmp / 'home'))
        mock_source = Path(os.environ.get('AGENT_MOCK_DIR', PROVIDERS / 'agentic-harness/mock'))
        mock = tmp / 'mock'
        shutil.copytree(mock_source, mock, ignore=shutil.ignore_patterns('.git', 'target', 'node_modules', '.watane-dev.json', 'logic.wasm'))
        folders = {part: Path(os.environ.get(part.upper().replace('-', '_') + '_MOD_DIR', PROVIDERS / part))
                   for part in ['attitudes', 'rating', 'ranking', 'deliberation', 'system-one', 'gateway', 'vault']}
        folders['triage'] = ROOT
        for part, source in folders.items():
            shutil.copytree(source, tmp / part, ignore=shutil.ignore_patterns('.git', 'target', 'node_modules', '.watane-dev.json', 'logic.wasm'))
        (tmp / 'attitudes/.watane-dev.json').write_text(json.dumps({'local_providers': {'agent': str(mock)}}))
        for part in ['rating', 'ranking']:
            (tmp / part / '.watane-dev.json').write_text(json.dumps({'local_providers': {'attitudes': str(tmp / 'attitudes')}}))
        (tmp / 'deliberation/.watane-dev.json').write_text(json.dumps({'local_providers': {
            'attitudes': str(tmp / 'attitudes'), 'agent': str(mock), 'system-one': str(tmp / 'system-one')}}))
        (tmp / 'system-one/.watane-dev.json').write_text(json.dumps({'local_providers': {'gateway': str(tmp / 'gateway')}}))
        (tmp / 'gateway/.watane-dev.json').write_text(json.dumps({'local_providers': {'vault': str(tmp / 'vault')}}))
        (tmp / 'triage/.watane-dev.json').write_text(json.dumps({'local_providers': {
            **{part: str(tmp / part) for part in ['attitudes', 'rating', 'ranking', 'deliberation']},
            'agent': str(mock)}}))
        preview = json.loads(command('watane-dev', 'serve', '--json', '--dir', str(tmp / 'triage'), env=env).splitlines()[-1])['result']
        try:
            exporter_spec = importlib.util.spec_from_file_location('export_target_work', ROOT / 'scripts/export_target_work.py')
            exporter = importlib.util.module_from_spec(exporter_spec)
            exporter_spec.loader.exec_module(exporter)
            fixture = (ROOT / 'tests/fixtures/S610_PLAN.md').read_text()
            source = {'format': 'triage-target-work-v1',
                      'entries': exporter.plan_entries(fixture, 'civic-tech-pioneer/watane')}
            args = {'space': 's610', 'source': 'watane-target-work.json', 'markdown': json.dumps(source),
                    'rater-profile': None, 'comparer-profile': None, 'deliberation-roles': []}
            for _ in range(7):
                opened = page(preview, 'triage', 'api.open-board', args)
                if 'ok' in opened:
                    break
                approve(preview, 's610')
            assert 'ok' in opened, opened
            board = opened['ok']
            approve(preview, 's610')
            initial = page(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['ok']
            assert not initial['order'], initial  # F-OUT-3: unscored items are not placed
            subjects = [item['subject'] for item in initial['items']]
            for name, milli in [('importance', 7000), ('urgency', 7000), ('effort', 2000)]:
                dimension = next(row['id'] for row in initial['dimensions'] if row['name'] == name)
                rated = page(preview, 'triage', 'api.rate', {
                    'board': board, 'subject': subjects[0], 'dimension': dimension, 'milli': milli,
                })
                assert 'ok' in rated, rated
            compared = page(preview, 'triage', 'api.prefer', {
                'board': board, 'a': subjects[0], 'b': subjects[1], 'choice': 'a',
            })
            assert 'ok' in compared, compared
            drafts = page(preview, 'attitudes', 'api.drafts', {'space': 's610'})['ok']
            assert drafts, 'the comparison should create a draft'
            confirmed = page(preview, 'attitudes', 'owner.confirm', {
                'space': 's610', 'decisions': [
                    {'id': draft['id'], 'action': 'confirm', 'value': None} for draft in drafts
                ],
            })
            assert 'ok' in confirmed, confirmed
            # A score's ranking prior is another draft. Confirm it before expecting a placed row.
            for _ in range(10):
                drafts = page(preview, 'attitudes', 'api.drafts', {'space': 's610'})['ok']
                if not drafts:
                    time.sleep(0.2)
                    continue
                confirmed = page(preview, 'attitudes', 'owner.confirm', {
                    'space': 's610', 'decisions': [
                        {'id': draft['id'], 'action': 'confirm', 'value': None} for draft in drafts
                    ],
                })
                assert 'ok' in confirmed, confirmed
            for _ in range(30):
                before = page(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['ok']
                if before['order']:
                    break
                time.sleep(0.2)
            assert before['order'], 'confirmed score and prior should place an item'
            assert before['ratings'], 'confirmed rating should be visible before reads'
            assert not page(preview, 'attitudes', 'api.drafts', {'space': 's610'})['ok']
            before = page(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['ok']
            rows = tool(preview, 'read-order', {'board': board})
            assert len(rows) == 3, rows  # F-OUT-3: every active item
            assert 'private body' not in json.dumps(rows), rows
            items = {item['subject']: item for item in before['items']}
            placed = {row['subject'] for row in before['order']}
            assert len(placed) < len(rows), rows  # F-OUT-3: unplaced items keep no numbered place
            expected = [items[row['subject']] for row in before['order']]
            expected += [item for item in before['items'] if item['subject'] not in placed]
            assert [row['title'] for row in rows] == [item['title'] for item in expected]
            assert [row['link'] for row in rows] == [item['link'] for item in expected]
            for index, ordered in enumerate(before['order']):
                assert rows[index]['place'] == index + 1 and rows[index]['sureness'] == ordered['certainty']
            assert all(row['place'] is None and row['sureness'] == 'not placed yet' for row in rows[len(placed):])
            copied = page(preview, 'triage', 'api.copy-order', {'board': board, 'lens': {'population': 'people-first'}})['ok']
            assert copied == '\n'.join(f"{row['place']}. [{row['title']}]({row['link']})" for row in rows[:len(placed)])  # F-OUT-1, F-OUT-3
            assert page(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['ok'] == before
            assert page(preview, 'attitudes', 'api.drafts', {'space': 's610'})['ok'] == []
            withdrawn = page(preview, 'attitudes', 'owner.withdraw', {'space': 's610', 'identity': 'local/ranking'})
            assert 'ok' in withdrawn, withdrawn
            denied = tool(preview, 'read-order', {'board': board})
            assert denied.get('isError') is True, denied  # F-OUT-3: no item on refusal
            assert 'not_granted' in json.dumps(denied), denied
            assert 'First' not in json.dumps(denied), denied
            assert page(preview, 'attitudes', 'api.drafts', {'space': 's610'})['ok'] == []
            approve(preview, 's610')
            assert page(preview, 'triage', 'api.get', {'board': board, 'lens': {'population': 'people-first'}})['ok'] == before
        finally:
            subprocess.run(['watane-dev', 'serve', '--stop', '--json', '--dir', str(tmp / 'triage')],
                           env=env, capture_output=True, timeout=30)


if __name__ == '__main__':
    main()
