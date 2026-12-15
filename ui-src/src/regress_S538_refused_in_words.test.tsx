/** S538 F-AGT-4 regression: a refused rater turn (disabled role, unknown profile) keeps its words; TECHNICAL section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }], dimensions: [{ id: 'importance', name: 'Importance' }], ratings: [], order: [], work: [], 'rater-profile': 'p1', 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('regress_S538_refused_turn_in_words', async () => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async (name: string) => name === 'api.continue-import' ? { ok: true } : name === 'api.get' ? { ok: board } : name === 'api.run-rater' ? { err: 'refused' } : { ok: null }), on: () => undefined };
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  const button = await vi.waitFor(() => { const b = Array.from(host.querySelectorAll('button')).find(x => x.textContent === 'Run raters for all items'); expect(b).toBeDefined(); return b!; });
  button.click();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')).not.toBeNull());
  expect(host.querySelector('[role=alert]')?.textContent).not.toMatch(/Error: |^refused$/);
  expect(host.querySelector('[role=alert]')?.textContent).toContain('Attitudes');
  dispose();
});
