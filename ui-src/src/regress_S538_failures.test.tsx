/** S538 P1.3 regression: batch and per-item turns surface failures; TECHNICAL section 5. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking',
  items: [{ subject: 'a', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false }],
  dimensions: [{ id: 'd', name: 'Importance' }], ratings: [], order: [], work: [],
  'rater-profile': 'rater', 'comparer-profile': 'comparer', population: 'both',
  'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

for (const [label, buttonName, method] of [
  ['comparer batch', 'Run up to 20 pairs', 'api.run-comparer'],
  ['per-item rater', 'Run rater', 'api.run-rater'],
] as const) {
  for (const failure of ['session-limit', 'failed'] as const) {
    it(`regress_S538_${label}_${failure}_stops_and_alerts`, async () => {
      localStorage.setItem('triage-board', board.id);
      const call = vi.fn(async (name: string) => name === 'api.continue-import' ? { ok: true }
        : name === 'api.get' ? { ok: board } : name === method ? { err: failure } : { ok: null });
      window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
      const host = document.createElement('div'); document.body.append(host);
      const dispose = render(() => <App />, host);
      const button = await vi.waitFor(() => {
        const found = Array.from(host.querySelectorAll('button')).find(x => x.textContent === buttonName);
        expect(found).toBeDefined(); return found!;
      });
      button.click();
      await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain(failure === 'session-limit' ? 'Board plan.md is blocked' : 'failed'));
      expect(call.mock.calls.filter(([name]) => name === method)).toHaveLength(1);
      dispose();
    });
  }
}

for (const [buttonName, method, failure] of [
  ['Run up to 20 pairs', 'api.run-comparer', 'failed: no-pair claim-held:pair:1 session-limit'],
  ['Run rater', 'api.run-rater', 'failed: claim-held session-limit'],
  ['Run raters for all items', 'api.run-rater', 'failed: claim-held session-limit'],
] as const) {
  it(`regress_S538_${method}_does_not_sort_by_error_substring`, async () => {
    localStorage.setItem('triage-board', board.id);
    const call = vi.fn(async (name: string) => name === 'api.continue-import' ? { ok: true }
      : name === 'api.get' ? { ok: board } : name === method ? { err: failure } : { ok: null });
    window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    const button = await vi.waitFor(() => {
      const found = Array.from(host.querySelectorAll('button')).find(x => x.textContent === buttonName);
      expect(found).toBeDefined(); return found!;
    });
    button.click();
    await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain(failure));
    expect(host.querySelector('[role=alert]')?.textContent).not.toContain('Board plan.md is blocked');
    expect(call.mock.calls.filter(([name]) => name === method)).toHaveLength(1);
    dispose();
  });
}
