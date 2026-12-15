/** S538 regression: a held comparer pair is skipped within the awaited batch (design/TECHNICAL.md section 5). */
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
it('s538_f_agt_4_batch_comparer_skips_held_pair', async () => {
  localStorage.setItem('triage-board', board.id);
  const call = vi.fn(async (name: string, args: { skip?: string[] }) => {
    if (name === 'api.run-comparer') {
      if (!args.skip?.includes('pair:1')) return { err: 'claim-held:pair:1' };
      return { err: 'no-pair' };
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
  await vi.waitFor(() => expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer').length).toBeGreaterThan(1));
  await new Promise(resolve => setTimeout(resolve, 50));
  expect(host.textContent).not.toContain('claim-held');
  expect(host.querySelector('[role=status]')?.textContent).toContain('Skipped 1 held pair.');
  expect(call.mock.calls.filter(([name]) => name === 'api.run-comparer')[1][1].skip).toEqual(['pair:1']);
  dispose();
});
