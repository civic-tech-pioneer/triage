/** S321 page regressions, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }], dimensions: [{ id: 'importance', name: 'Importance' }], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
function mount(call: (name: string) => Promise<{ ok: unknown } | { err: string }>) { localStorage.setItem('triage-board', board.id); let changed: (() => void) | undefined; window.watane = { call: vi.fn((name: string) => name === 'api.continue-import' ? Promise.resolve({ ok: true }) : call(name)), on: handler => { changed = () => handler({ type: 'event', function: 'board-changed' }); } }; const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host); return { host, changed: () => changed?.(), dispose }; }
it('ac1_lens_selection_survives_refresh_and_rating', async () => {
  const { host, changed, dispose } = mount(async name => name === 'api.get' ? { ok: board } : { ok: null });
  const select = await vi.waitFor(() => { const element = host.querySelector<HTMLSelectElement>('nav select'); expect(element).not.toBeNull(); return element!; });
  select.value = 'agents'; select.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(select.value).toBe('agents'));
  changed(); await vi.waitFor(() => expect(select.value).toBe('agents'));
  const rating = host.querySelector<HTMLSelectElement>('[aria-label="Alpha: Importance"]')!;
  rating.value = '9000'; rating.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(window.watane.call).toHaveBeenCalledWith('api.rate', { board: 'b', subject: 'a', dimension: 'importance', milli: 9000 }));
  await vi.waitFor(() => expect(select.value).toBe('agents'));
  dispose();
});
it('ac2_successful_later_refresh_clears_session_failure', async () => {
  let failed = false; const { host, changed, dispose } = mount(async name => name === 'api.get' && failed ? { err: 'session_refused' } : { ok: board });
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull()); failed = true; changed();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('session was refused'));
  failed = false; changed(); await vi.waitFor(() => expect(host.querySelector('[role=alert]')).toBeNull()); dispose();
});
it('ac3_role_conflict_has_actionable_words', async () => {
  const { host, dispose } = mount(async name => name === 'api.get' ? { err: 'role_conflict' } : { ok: null });
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('already running on another board'));
  expect(host.querySelector('[role=alert]')?.textContent).not.toContain('role_conflict'); dispose();
});
