/** S547 #135 batch and single-turn wording, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [{ subject: 'a', title: 'Alpha', body: '', link: '', gone: false }], dimensions: [{ id: 'd', name: 'Importance' }, { id: 'e', name: 'Urgency' }], ratings: [], order: [], work: [], 'rater-profile': 'rater', 'comparer-profile': 'comparer', population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
const button = (host: HTMLElement, label: string) => Array.from(host.querySelectorAll('button')).find(b => b.textContent === label)!;
const mount = (turn: (name: string, args: Record<string, unknown>) => { ok: unknown } | { err: string }) => {
  localStorage.setItem('triage-board', board.id);
  window.watane = { call: vi.fn(async (name: string, args: Record<string, unknown>) => name === 'api.continue-import' ? { ok: true } : name === 'api.get' ? { ok: board } : turn(name, args)), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  return { host, dispose: render(() => <App />, host) };
};
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('s547_ac2_batch_counts_held_raters', async () => {
  const { host, dispose } = mount((name, args) => name === 'api.run-rater' && args.dimension === 'd' ? { err: 'claim-held' } : { ok: null });
  await vi.waitFor(() => expect(button(host, 'Run raters for all items')).toBeDefined());
  button(host, 'Run raters for all items').click();
  await vi.waitFor(() => expect(host.querySelector('[role=status]')?.textContent).toContain('Skipped 1 held'));
  expect(host.querySelector('[role=status]')?.textContent).toContain('Ran 1 rater');
  dispose();
});
it('s547_ac2_batch_keeps_completed_count_on_session_limit', async () => {
  const { host, dispose } = mount((name, args) => name === 'api.run-rater' && args.dimension === 'e' ? { err: 'session-limit' } : { ok: null });
  await vi.waitFor(() => expect(button(host, 'Run raters for all items')).toBeDefined());
  button(host, 'Run raters for all items').click();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('blocked'));
  expect(host.querySelector('[role=status]')?.textContent).toContain('Ran 1 rater');
  dispose();
});
it('s547_ac2_single_turn_has_single_turn_words', async () => {
  const { host, dispose } = mount(name => name === 'api.run-rater' ? { err: 'session-limit' } : { ok: null });
  await vi.waitFor(() => expect(button(host, 'Run rater')).toBeDefined());
  button(host, 'Run rater').click();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('blocked'));
  expect(host.querySelector('[role=alert]')?.textContent).toContain('Start this turn again later');
  dispose();
});
