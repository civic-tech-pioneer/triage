/** S339 review round 2: host failures must outrank stale grant notices (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 's', ranking: 'r', items: [], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 0, tested: [], 'test-issue': 'not_granted', 'deliberation-roles': [] };
class WataneError extends Error { constructor(public code: string, message: string) { super(message); this.name = 'WataneError'; } }
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('regress_S339_disabled_deliberation_over_stale_not_granted', async () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') throw new WataneError('not_granted', 'provider deliberation is disabled or unavailable');
    return { ok: name === 'api.continue-import' ? true : board };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable right now.'));
  expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  expect(host.querySelectorAll('.error')).toHaveLength(1);
  dispose();
});
it('regress_S339_trap_over_stale_not_granted', async () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') throw new WataneError('trap', 'error while executing at wasm backtrace: deliberation.wasm!abort');
    return { ok: name === 'api.continue-import' ? true : board };
  }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.querySelector('section[aria-label="Top, tested"] button')).not.toBeNull());
  host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!.click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable right now.'));
  expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  expect(host.querySelectorAll('.error')).toHaveLength(1);
  dispose();
});
// S345 (#73, S339 r3 P3.1): the ruling's "always" and "only the plain sentence", pinned against the hand mutants M5 to M7.
const top = (host: HTMLElement) => host.querySelector<HTMLButtonElement>('section[aria-label="Top, tested"] button')!;
it('regress_S339_host_trap_survives_board_event', async () => {
  localStorage.setItem('triage-board', 'b');
  let notify: (event: { type: string }) => void = () => {};
  const call = vi.fn(async (name: string) => { if (name === 'api.test-top') throw new WataneError('trap', 'wasm abort'); return { ok: name === 'api.continue-import' ? true : board }; });
  window.watane = { call, on: (fn: typeof notify) => { notify = fn; } } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(top(host)).not.toBeNull()); top(host).click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable right now.'));
  const gets = call.mock.calls.filter(([n]) => n === 'api.get').length; notify({ type: 'changed' });
  await vi.waitFor(() => expect(call.mock.calls.filter(([n]) => n === 'api.get').length).toBeGreaterThan(gets));
  await new Promise(resolve => setTimeout(resolve, 0));
  expect(host.querySelectorAll('[role="alert"]')).toHaveLength(1);
  expect(host.querySelectorAll('.error')).toHaveLength(1);
  expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable right now.');
  dispose();
});
it('regress_S339_host_trap_after_provider_err', async () => {
  localStorage.setItem('triage-board', 'b'); let attempt = 0; let issue: string | null = null;
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') { attempt++; if (attempt === 1) { issue = 'ranking_unavailable'; return { err: 'ranking_unavailable' }; } throw new WataneError('trap', 'wasm abort'); }
    return { ok: name === 'api.continue-import' ? true : { ...board, 'test-issue': issue } }; }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(top(host)).not.toBeNull()); top(host).click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('ranking_unavailable'));
  await vi.waitFor(() => expect(top(host).disabled).toBe(false)); top(host).click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable right now.'));
  expect(host.querySelectorAll('.error')).toHaveLength(1);
  dispose();
});
it('regress_S339_host_not_granted_refusal_not_silent', async () => {
  localStorage.setItem('triage-board', 'b');
  window.watane = { call: vi.fn(async (name: string) => {
    if (name === 'api.test-top') throw new WataneError('not_granted', 'provider deliberation is disabled or unavailable (not_granted)');
    return { ok: name === 'api.continue-import' ? true : board }; }), on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host); const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(top(host)).not.toBeNull()); top(host).click();
  await vi.waitFor(() => expect(host.querySelector('[role="alert"]')?.textContent).toContain('Deliberation is unavailable right now.'));
  expect(host.querySelectorAll('.error')).toHaveLength(1);
  dispose();
});
