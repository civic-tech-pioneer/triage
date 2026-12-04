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
  dispose();
});
