/** S547 #138 import conflict recovery, owned by design/TECHNICAL.md sections 5 and 7. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';
const board: Board = { id: 'b', source: 'plan.md', space: 's', scale: 'scale', ranking: 'ranking', items: [], dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null, 'comparer-profile': null, population: 'both', 'import-pending': 1, tested: [], 'test-issue': null, 'deliberation-roles': [] };
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
for (const conflicts of [1, 2]) {
  it(`s547_ac2_import_retries_one_of_${conflicts}_conflicts`, async () => {
    localStorage.setItem('triage-board', board.id);
    let steps = 0;
    const call = vi.fn(async (name: string) => {
      if (name === 'api.list-boards') return { ok: [] };
      if (name === 'api.continue-import') return ++steps <= conflicts ? { err: 'conflict' } : { ok: true };
      if (name === 'api.get') return { ok: board };
      return { ok: null };
    });
    window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
    const host = document.createElement('div'); document.body.append(host);
    const dispose = render(() => <App />, host);
    if (conflicts === 1) {
      await vi.waitFor(() => expect(host.querySelector('nav select')).not.toBeNull());
      expect(steps).toBe(2); // F-TOP-2: a second page can continue after its first conflict.
      expect(host.querySelector('[role=alert]')).toBeNull();
    } else {
      await vi.waitFor(() => expect(host.querySelector('[role=alert]')?.textContent).toContain('busy'));
      expect(steps).toBe(2);
    }
    dispose();
  });
}
