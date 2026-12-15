/** S538 regression: the batch quietly skips a first held pair (design/TECHNICAL.md section 5). */
import { render } from 'solid-js/web';
import { afterEach, expect, it, vi } from 'vitest';
import App, { type Board } from './App';

const board: Board = {
  id: 'board:1', source: 'plan.md', space: 's', scale: 'scale:1', ranking: 'ranking:1',
  items: [
    { subject: 'item:1', title: 'Alpha', body: '', link: 'plan.md#L1', gone: false },
    { subject: 'item:2', title: 'Beta', body: '', link: 'plan.md#L2', gone: false },
  ],
  dimensions: [], ratings: [], order: [], work: [],
  'rater-profile': null, 'comparer-profile': 'comparer', population: 'both', 'import-pending': 0, tested: [], 'test-issue': null, 'deliberation-roles': [],
};

afterEach(() => { localStorage.clear(); document.body.replaceChildren(); });
it('s538_f_agt_4_batch_first_claim_held', async () => {
  localStorage.setItem('triage-board', board.id);
  // Another session holds the first pair. The next selection has no pair left.
  const call = vi.fn(async (name: string, args: { skip?: string[] }) => {
    if (name === 'api.run-comparer') return args.skip?.length ? { err: 'no-pair' } : { err: 'claim-held:pair:1' };
    if (name === 'api.continue-import') return { ok: true };
    return { ok: board };
  });
  window.watane = { call, on: vi.fn() } as unknown as typeof window.watane;
  const host = document.createElement('div'); document.body.append(host);
  const dispose = render(() => <App />, host);
  await vi.waitFor(() => expect(host.textContent).toContain('Run up to 20 pairs'));
  const batch = Array.from(host.querySelectorAll('button')).find(button => button.textContent === 'Run up to 20 pairs')!;
  batch.click();
  await vi.waitFor(() => expect(call.mock.calls.some(([name]) => name === 'api.run-comparer')).toBe(true));
  await vi.waitFor(() => expect(batch.disabled).toBe(false));
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(host.querySelector('[role="alert"]')).toBeNull();
  dispose();
});
