/** S613 setup and top links, owned by design/TECHNICAL.md sections 2 and 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 'board-a', scale: 'scale', ranking: 'rank',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null,
  'comparer-profile': null, population: 'people', 'import-pending': 0,
  tested: [{ subject: 'a', question: 'question:abc', answer: 400, 'holds-up': 4200, 'judge-waiting': true }],
  'test-issue': null, 'deliberation-roles': ['judge'],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('ac1_f_agt_1_setup_names_both_judge_grants_for_the_entered_space', async () => {
  window.watane = { call: vi.fn(async () => ({ ok: [] })), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  const source = host.querySelector('section[aria-label="Source"]')!;
  const input = source.querySelector<HTMLInputElement>('input')!;
  input.value = 'board-b'; input.dispatchEvent(new Event('input', { bubbles: true }));
  expect(source.textContent).toContain('judge-claim');
  expect(source.textContent).toContain('judge-edge');
  expect(source.querySelector<HTMLAnchorElement>('a[href*="space="]')?.href).toContain('space=board-b');
  dispose();
});

it('ac2_f_top_1_tested_item_links_to_its_question', async () => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async (name: string) => ({ ok: name === 'api.continue-import' ? true : name === 'api.list-boards' ? [{ id: board.id, source: board.source, space: board.space }] : board })), on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('.tested li a')).not.toBeNull());
  expect(host.querySelector<HTMLAnchorElement>('.tested li a[href*="question="]')?.href).toContain('question=question%3Aabc');
  expect(host.querySelector('.tested li')?.textContent).toContain('Waiting for Jev');
  expect(host.querySelector('.tested li')?.textContent).toContain('judge-claim');
  expect(host.querySelector('.tested li')?.textContent).toContain('judge-edge');
  expect(host.querySelector<HTMLAnchorElement>('.tested .judge-waiting a')?.href).toContain('space=board-a');
  expect(host.querySelector('.tested li')?.textContent).toContain('no further click is needed');
  dispose();
});
