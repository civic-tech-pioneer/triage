/** S323 event and grant regressions, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 's', ranking: 'r', items: [], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('s323_ac1_event_burst_gets_board_once', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string; function?: string }) => void = () => {};
  const call = vi.fn(async (name: string) => name === 'api.continue-import' ? { ok: true } : { ok: board });
  window.watane = { call, on: fn => { notify = fn; } } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
  call.mockClear();
  for (let i = 0; i < 10; i++) notify({ type: i % 2 ? 'changed' : 'event', function: 'board-changed' });
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.get')).toHaveLength(1));
  dispose();
});
it('s323_ac2_test_top_refusal_has_one_true_grant_line', async () => {
  localStorage.setItem('triage-board', 'b'); let refused = false;
  window.watane = { call: vi.fn(async (name: string) => { if (name === 'api.test-top') { refused = true; return { err: 'not_granted' }; } return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': refused ? 'not_granted' : null } }; }), on: vi.fn() } as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1));
  expect(host.querySelector('[role="alert"]')!.textContent).toContain("deliberation's access to triage items");
  dispose();
});
