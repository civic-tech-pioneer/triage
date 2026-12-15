/** S538 regression: the batch awaits a comparer turn before starting the next (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'ranking:1',
  items: [
    { subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false },
    { subject: 'item:2', title: 'Beta', body: '', link: 'plan.md#L2', gone: false },
    { subject: 'item:3', title: 'Gamma', body: '', link: 'plan.md#L3', gone: false },
  ],
  dimensions: [], ratings: [], order: [], work: [],
  'rater-profile': null, 'comparer-profile': 'comparer', population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('s538_f_rnk_1_batch_comparer_awaits_the_one_turn', async () => {
  localStorage.setItem('triage-board', board.id);
  let release: () => void = () => {};
  const gate = new Promise<void>(resolve => { release = resolve; });
  let next = 1;
  const call = vi.fn(async (name: string) => {
    if (name === 'api.run-comparer') {
      if (next > 3) return { err: 'no-pair' };
      if (next === 1) await gate;
      return { ok: `pair:${next++}` };
    }
    if (name === 'api.continue-import') return { ok: true };
    return { ok: board };
  });
  window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.textContent).toContain('Run up to 20 pairs'));
  const batch = Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Run up to 20 pairs')!;
  batch.click();
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer')).toHaveLength(1));
  release();
  await vi.waitFor(() => expect(batch.disabled).toBe(false));
  expect(host.textContent).toContain('Compared 3 pairs. No more pairs left.');
  expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer')).toHaveLength(4);
  dispose();
});
