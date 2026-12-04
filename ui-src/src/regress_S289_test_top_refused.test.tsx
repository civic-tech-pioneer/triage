/** Regression from review r2 F2.2: a refused "Test the top again" still refreshes the board (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'ranking:1',
  items: [{ subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [], ratings: [], order: [], work: [],
  'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('regress_S289_refused_test_top_refreshes', async () => {
  localStorage.setItem('triage-board', board.id);
  let refused = false;
  const call = vi.fn(async (name: string) => {
    if (name === 'api.test-top') { refused = true; return { err: 'not_granted' }; }
    if (name === 'api.continue-import') return { ok: true };
    return { ok: refused ? { ...board, 'test-issue': 'not_granted' } : board };
  });
  window.watane = { call, on: vi.fn() };
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  const panel = () => host.querySelector('section[aria-label="Top, tested"]')!;
  await vi.waitFor(() => expect(panel()).not.toBeNull());
  expect(panel().textContent).not.toContain("Approve deliberation's access");
  Array.from(panel().querySelectorAll('button')).find(button => button.textContent === 'Test the top again')!.click();
  await vi.waitFor(() => expect(panel().textContent).toContain("Approve deliberation's access to triage items in Attitudes"));
  dispose();
});
