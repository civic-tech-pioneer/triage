/** S623 user-sim r2: returning after a refused import finishes every batch, not one; design/TECHNICAL.md section 4. */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const view = (pending: number): Board => ({
  id: 'a', source: 'a.md', space: 's', scale: 'scale', ranking: 'ranking', items: [],
  dimensions: [], ratings: [], order: [], work: [], 'rater-profile': null,
  'comparer-profile': null, population: 'people-first', 'import-pending': pending,
  tested: [], 'test-issue': null, 'deliberation-roles': [],
});
afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });

it('regress_S623_import_batches_on_return', async () => {
  let granted = false; let pending = 70;
  localStorage.setItem('triage-board', 'a');
  const call = vi.fn(async (name: string) => {
    if (name === 'api.list-boards') return { ok: [{ id: 'a', source: 'a.md', space: 's' }] };
    if (name === 'api.continue-import') {
      if (!granted) return { err: 'not_granted' };
      pending = Math.max(0, pending - 30); return { ok: pending === 0 };
    }
    if (name === 'api.get') return granted ? { ok: view(pending) } : { err: 'not_granted' };
    return { ok: null };
  });
  window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.textContent).toContain('Access not granted'));
  granted = true;
  window.dispatchEvent(new Event('blur'));
  window.dispatchEvent(new Event('focus'));
  await new Promise(resolve => setTimeout(resolve, 300));
  // 70 entries left at 30 per step: the return must keep going until continue-import answers true.
  expect(pending).toBe(0);
  dispose();
});
