/** S321 page regressions, owned by design/TECHNICAL.md section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }], dimensions: [{ id: 'importance', name: 'Importance' }], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
function mount(call: (name: string) => Promise<{ ok: unknown } | { err: string }>) { localStorage.setItem('triage-board', board.id); let changed: (() => void) | undefined; window.watane = { call: vi.fn((name: string) => name === 'api.continue-import' ? Promise.resolve({ ok: true }) : call(name)), on: handler => { changed = () => handler({ type: 'event', function: 'board-changed' }); } }; const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host); return { host, changed: () => changed?.(), dispose }; }
it('ac1_lens_selection_survives_refresh_and_rating', async () => {
  let stored: Board['population'] = 'both'; const { host, changed, dispose } = mount(async name => { if (name === 'api.set-lens') stored = 'agents'; return name === 'api.get' ? { ok: { ...board, population: stored } } : { ok: null }; });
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
it('ac2_successful_later_refresh_clears_unavailable_failure', async () => {
  let failed = false; const { host, changed, dispose } = mount(async name => name === 'api.get' && failed ? { err: 'unavailable' } : { ok: board });
  await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull()); failed = true; changed();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('unavailable'));
  failed = false; changed(); await vi.waitFor(() => expect(host.querySelector('[role=alert]')).toBeNull()); dispose();
});
it('ac3_role_conflict_has_actionable_words', async () => {
  const { host, dispose } = mount(async name => name === 'api.get' ? { err: 'role_conflict' } : { ok: null });
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('role or rating scale'));
  expect(host.querySelector('[role=alert]')?.textContent).not.toContain('role_conflict'); dispose();
});
it('regress_S321_run_error_survives_background_refresh', async () => {
  const { host, changed, dispose } = mount(async name => name === 'api.set-lens' ? { err: 'unavailable' } : { ok: board });
  const select = await vi.waitFor(() => { const e = host.querySelector<HTMLSelectElement>('nav select'); expect(e).not.toBeNull(); return e!; });
  select.value = 'agents'; select.dispatchEvent(new Event('change', { bubbles: true }));
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('unavailable'));
  changed(); await new Promise(r => setTimeout(r, 50));
  expect(host.querySelector('[role=alert]')?.textContent).toContain('unavailable');
  dispose();
});
it('regress_S321_role_disabled_in_words', async () => {
  const { host, dispose } = mount(async name => name === 'api.get' ? { ok: { ...board, 'rater-profile': 'p1' } } : name === 'api.run-rater' ? { err: 'refused' } : { ok: null });
  const button = await vi.waitFor(() => { const b = Array.from(host.querySelectorAll('button')).find(x => x.textContent === 'Run raters for all items'); expect(b).toBeDefined(); return b!; });
  button.click();
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')).not.toBeNull());
  expect(host.querySelector('[role=alert]')?.textContent).not.toMatch(/Error: |^refused$/);
  expect(host.querySelector('[role=alert]')?.textContent).toContain('Attitudes');
  dispose();
});
it('regress_S321_role_conflict_names_the_profile', async () => {
  const { host, dispose } = mount(async name => name === 'api.get' ? { err: 'role_conflict' } : { ok: null });
  await vi.waitFor(() => expect(host.querySelector('[role=alert]')).not.toBeNull());
  const text = host.querySelector('[role=alert]')?.textContent ?? '';
  expect(text).not.toContain('Finish that run');
  expect(text.toLowerCase()).toContain('profile');
  expect(text).toContain('another space');
  expect(text).toContain('Attitudes lists');
  expect(text).toContain('Rater profile');
  expect(text).toContain('dimension, give it another name');
  dispose();
});
it('regress_S321_unselected_lens_follows_rating_and_external_choice', async () => {
  let stored: Board['population'] = 'both'; const { host, changed, dispose } = mount(async name => name === 'api.get' ? { ok: { ...board, population: stored } } : { ok: null });
  const select = await vi.waitFor(() => { const e = host.querySelector<HTMLSelectElement>('nav select'); expect(e).not.toBeNull(); return e!; });
  stored = 'people'; changed(); await vi.waitFor(() => expect(select.value).toBe('people')); // F-AGT-2: a rating switches the default.
  stored = 'agents'; changed(); await vi.waitFor(() => expect(select.value).toBe('agents')); // A selection on another device is visible.
  dispose();
});
it('regress_S321_set_lens_in_flight_keeps_the_chosen_value', async () => {
  let release: (() => void) | undefined; const pending = new Promise<void>(resolve => { release = resolve; });
  let stored: Board['population'] = 'both'; const { host, changed, dispose } = mount(async name => {
    if (name === 'api.set-lens') { await pending; stored = 'agents'; return { ok: null }; }
    return name === 'api.get' ? { ok: { ...board, population: stored } } : { ok: null };
  });
  const select = await vi.waitFor(() => { const e = host.querySelector<HTMLSelectElement>('nav select'); expect(e).not.toBeNull(); return e!; });
  select.value = 'agents'; select.dispatchEvent(new Event('change', { bubbles: true }));
  changed(); await new Promise(resolve => setTimeout(resolve, 20)); expect(select.value).toBe('agents');
  release?.(); await vi.waitFor(() => expect(select.value).toBe('agents')); dispose();
});
